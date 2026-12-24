using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.InteropServices;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;

namespace ShotBot;

/// <summary>
/// Drives the client from a text file so screenshots can be taken without anyone at the keyboard.
/// Reads SHOTBOT_DIR/commands.txt one line at a time (new lines may be appended while it runs):
///   cmd /tp =x =y =z        send any chat line
///   qcmd /setblock ...      send a chat line and go on after 0.1 s (cmd waits 0.6 s): pen walls of a hundred setblocks
///   cmdseq <ms> /a || /b    send chat lines <ms> apart within one step (a spawn and its AI removal 0.15 s later: a step
///                           costs about 0.5 s, and a predator reached the camera before the next step froze it)
///   pen r [wall wood clear] the player hovers 3.5 up over a pen's centre: remember it (half size r); later orbits in it first
///                           teleport the animal back to the centre and keep the camera inside the walls (pen off: forget it).
///                           With a wall block (e.g. game:rock-granite) it also builds the pen in this one step: air over the old
///                           rings of the comma list clear (y -3 and -2), the wall ring at y -3 and the wood fence on it at y -2,
///                           20 setblocks a second (one rig step per line costs about half a second)
///   tp x y z                teleport (absolute block coordinates) and wait until arrived
///   tpr x yrel z            teleport, y relative to sea level
///   look heading pitch      heading in compass degrees (0 N, 90 E), pitch in degrees (negative = down)
///   ready [radius]          wait until the chunks within radius blocks (default 64) are loaded, then 2.5 s
///   fov degrees
///   camyaw heading pitch [body]  turns only the camera (the overhead camera comes round the player); body: hold the body facing that heading until the next look
///   setbool name true|false a client setting, e.g. immersiveFpMode false
///   setint|setfloat name value  a client setting, e.g. setfloat sepiaLevel 0.2
///   nudge fwd [right] [up]  teleports that many blocks along (level), right of and above the present heading
///   vd blocks               view distance
///   hud off|on
///   closeguis               closes every open dialog (confirms the character creation dialog)
///   handbook [page]         opens the handbook, and a page of it by page code
///   hbscroll fraction       scrolls the open handbook page (0 top, 1 bottom)
///   respawn                 presses the Respawn button of the death dialog
///   pause off|on
///   focus                   brings the game window to the front
///   slot n                  selects hotbar slot n (0-9), e.g. to hold a lit torch
///   daylight [off]          a clear, bright day whatever the weather and fog, this client only
///   hold ms key...          holds hotkeys (e.g. walkforward sprint) down for ms, as if pressed, then lets go (immersive mouse mode on meanwhile, so sprint counts unfocused)
///   wait ms
///   waitchat [ms]           wait until a chat line has arrived since the last cmd (its reply), at most ms (default 30000), then 0.5 s
///   hbaudit, recipeaudit    our handbook pages and grid recipes as the running game sees them, to files in SHOTBOT_DIR (Audit.cs)
///   animwatch text [secs]   logs each change of the running animations of the nearest entity whose code contains text
///   approach text [dist]    teleports to dist blocks (default 3) from the nearest entity whose code contains text, on the near side
///   lookat text             turns to the nearest entity (not a player) within 64 blocks whose code contains text
///   freeze text             holds every entity of the exact type of the nearest entity whose code contains text (within 96 blocks) still, by the
///                           server command /rw freeze (Asset Pack, RigFreeze.cs: active tasks stopped, taskai removed, controls and motion cleared;
///                           `rmbh taskai` alone leaves a walking animal walking, and `stoptask <code>` matches nothing: no vanilla task has an id).
///                           Then samples its position twice, 1 s apart, and logs "freeze text: STOPPED" or "STILL MOVING (x blocks)"
///   anims text              logs one line with the animations running on the nearest loaded entity whose code contains text, e.g.
///                           "anims tamedhorse: walk(1.0) idle(0.0)" (code(easing factor): 1 = fully on, falling to 0 as it eases out)
///   lookatap text AP        turns so the crosshair lands on the named attachment point's selection box (HeadAP, MidAP) of the nearest
///                           entity whose code contains text (its animator's pose, via the selection-boxes behaviour); logs the box the
///                           crosshair then selects (selectionBoxIndex, 1 + the box's index when it hits)
///   use ms [hotkey...]      right mouse button held for ms (default 200) on whatever the crosshair targets, the listed hotkeys held
///                           as well (pressed 150 ms before the button and held until it is released) (use 300 sprint = Ctrl + right click); logs the held stack before and after
///   drop [n]                drops n items (default 1) from the active hotbar slot as the player's own drop (inventory manager); logs the stack before and after
///   movewait                waits until something (a goto, a threshold) has moved the player more than 50 blocks, at most 60 s
///   fps seconds [label] [bg]  samples the frame times for that long and logs and chats one "#fps" line (frames, fps, mean/p50/p95/p99/max ms, entities loaded on this client); used to compare levels
///   mark name               append "name x y z heading pitch HH:mm:ss.fff unixms" (where the player stands now, and the clock to the ms) to marks.txt and chat.txt
///   shot name               screenshot, moved to SHOTBOT_DIR/name.png
///   mega name               2x screenshot
/// Every tick it also closes the escape menu, unpauses, and re-hides the HUD if it was asked to.
/// After every command it writes status.txt. Chat output goes to chat.txt.
/// </summary>
public class ShotBotSystem : ModSystem, IRenderer
{
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();

    ICoreClientAPI capi;
    string dir;
    int done;
    DateTime waitUntil = DateTime.MinValue, lastTick = DateTime.MinValue;
    string pendingShot;
    // the game names screenshots by the second and logs "Screenshot failed ... used by another process" when another client wrote the
    // same name: such a shot is retaken (never the newest file of the shared folder, which would be the other client's frame)
    volatile bool shotFailed; int shotTries; DateTime retakeAt = DateTime.MinValue; string pendingKey;
    int chatLines, chatAtCmd;
    // the last chat line that named a view ("... look <heading> <pitch>", as /rw zoo tp replies) and its line number
    double lookH, lookP; int lookLine = -1;
    DateTime shotAt;
    bool hudHidden;
    float? pinBodyYaw;  // camyaw <heading> <pitch> <body heading>: the body held facing this yaw (cleared by look)
    // Someone at the keyboard pressing Escape must win: stop auto-closing after a burst of repeats
    bool keepMap;  // keepmap on: the world map dialog is left open (for a map screenshot)
    DateTime recoverBurstStart = DateTime.MinValue; int recoverBurst; DateTime recoverMutedUntil = DateTime.MinValue;
    // the pen the last "pen" verb stood over: centre x, z and the inner half size (orbit keeps the camera inside it)
    double penX, penZ, penIn = -1;
    System.Collections.Generic.Queue<string> burst = new System.Collections.Generic.Queue<string>();
    DateTime burstNext;
    // pending conditions
    Func<bool> condition; DateTime conditionTimeout; string conditionName; Action onConditionMet;

    public double RenderOrder => 1;
    public int RenderRange => 1;

    public override bool ShouldLoad(EnumAppSide side) => side == EnumAppSide.Client;

    public override void StartClientSide(ICoreClientAPI api)
    {
        capi = api;
        api.Logger.EntryAdded += (type, msg, args) => { if (type == EnumLogType.Error && msg != null && msg.Contains("Screenshot failed")) shotFailed = true; };
        dir = Environment.GetEnvironmentVariable("SHOTBOT_DIR") ?? Path.Combine(GamePaths.DataPath, "shotbot");
        Directory.CreateDirectory(dir);
        File.WriteAllText(Path.Combine(dir, "chat.txt"), "");
        Log("shotbot started, dir " + dir);
        api.Event.LevelFinalize += () =>
        {
            var spawn = api.World.DefaultSpawnPosition;
            File.WriteAllText(Path.Combine(dir, "ready.txt"), $"seed {api.World.Seed}\nsealevel {api.World.SeaLevel}\n"
                + (spawn == null ? "" : string.Format(CultureInfo.InvariantCulture, "spawn {0:0.##} {1:0.##} {2:0.##}\n", spawn.X, spawn.Y, spawn.Z)));
            Log("level finalized");
        };
        api.Event.ChatMessage += (int groupId, string message, EnumChatType type, string data) =>
        {
            chatLines++;
            var lm = System.Text.RegularExpressions.Regex.Match(message ?? "", @"\blook (-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?)");
            if (lm.Success) { lookH = D(lm.Groups[1].Value); lookP = D(lm.Groups[2].Value); lookLine = chatLines; }
            try { File.AppendAllText(Path.Combine(dir, "chat.txt"), message + "\n"); } catch { }
        };
        api.Event.RegisterRenderer(this, EnumRenderStage.Done, "shotbot");
    }

    // ModSystem.Dispose and IRenderer.Dispose: one override (a plain Dispose() hid the mod system's)
    public override void Dispose() => base.Dispose();

    void Log(string s)
    {
        try { File.AppendAllText(Path.Combine(dir, "log.txt"), $"{DateTime.Now:HH:mm:ss} {s}\n"); } catch { }
    }

    bool IsPaused()
    {
        var p = capi.World.GetType().GetField("IsPaused", BindingFlags.Instance | BindingFlags.Public);
        return p != null && (bool)p.GetValue(capi.World);
    }

    bool HudVisible()
    {
        var p = capi.GetType().GetProperty("HideGuis", BindingFlags.Instance | BindingFlags.Public);
        if (p == null) return true;
        return !(bool)p.GetValue(capi);
    }

    void Status()
    {
        var e = capi.World?.Player?.Entity;
        if (e == null) return;
        double heading = Heading(e);
        heading = ((heading % 360) + 360) % 360;
        string guis = string.Join(",", capi.Gui.OpenedGuis.Select(g => g.GetType().Name).Where(n => !n.StartsWith("Hud")));
        File.WriteAllText(Path.Combine(dir, "status.txt"),
            string.Format(CultureInfo.InvariantCulture, "pos {0:0.00} {1:0.00} {2:0.00}\nheading {3:0.0}\npitch {4:0.0}\nsealevel {5}\nhour {6:0.00}\ndone {7}\npaused {8}\nhud {9}\nguis {10}\n",
                e.Pos.X, e.Pos.Y, e.Pos.Z, heading, 180 - e.Pos.Pitch * 180 / Math.PI, capi.World.SeaLevel, capi.World.Calendar.HourOfDay, done, IsPaused(), HudVisible(), guis));
    }

    DateTime holdUntil = DateTime.MinValue;
    int[] holdKeys = Array.Empty<int>();
    bool? holdImmersive;

    /// <summary>The client's own key state (ClientMain.KeyboardState), which the player's controls read every tick.</summary>
    bool[] KeyState() => capi.World.GetType().GetField("KeyboardState", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)?.GetValue(capi.World) as bool[];

    DateTime useUntil = DateTime.MinValue, useFrom = DateTime.MinValue;

    // lookatap keeps the crosshair on the slot while the animal moves (re-aimed every frame) until the next look/lookat/lookatap/camyaw/orbit
    Vintagestory.API.Common.Entities.Entity trackEnt; object trackBeh; int trackIdx = -1;

    void TrackAp()
    {
        if (trackEnt == null) return;
        if (!trackEnt.Alive && trackEnt.World == null) { trackEnt = null; return; }
        var e = capi.World.Player?.Entity; if (e == null) return;
        var at = trackBeh.GetType().GetMethod("GetCenterPosOfBox")?.Invoke(trackBeh, new object[] { trackIdx }) as Vec3d;
        if (at == null) return;
        Vec3d eye = e.Pos.XYZ.Add(0, e.LocalEyePos.Y, 0);
        double dx = at.X - eye.X, dy = at.Y - eye.Y, dz = at.Z - eye.Z;
        float yaw = GameMath.Mod((float)(Math.PI - Math.Atan2(dx, -dz)), (float)(Math.PI * 2));
        float pitch = (float)(Math.PI - Math.Atan2(dy, Math.Sqrt(dx * dx + dz * dz)));
        capi.Input.MouseYaw = yaw; capi.Input.MousePitch = pitch;
        e.Pos.Yaw = yaw; e.Pos.Pitch = pitch; e.BodyYaw = yaw; e.BodyYawServer = yaw; e.Pos.HeadYaw = 0; e.Pos.HeadPitch = 0;
    }

    void Hold(DateTime now)
    {
        if (useUntil != DateTime.MinValue)
        {
            capi.Input.InWorldMouseButton.Right = now >= useFrom && now < useUntil;
            if (now >= useUntil) useUntil = DateTime.MinValue;
        }
        if (holdKeys.Length == 0) return;
        bool[] keys = KeyState();
        bool on = now < holdUntil;
        if (keys != null) foreach (int k in holdKeys) if (k >= 0 && k < keys.Length) keys[k] = on;
        if (on) return;
        holdKeys = Array.Empty<int>();
        if (holdImmersive is bool was) capi.Settings.Bool["immersiveMouseMode"] = was;
        holdImmersive = null;
        Log("hold released");
    }

    // fps: the frame times (ms) of the sampling window, while one is open
    System.Collections.Generic.List<double> fpsFrames; DateTime fpsUntil; string fpsLabel; DateTime fpsStart;

    void FpsReport()
    {
        var f = fpsFrames; fpsFrames = null;
        if (f == null || f.Count == 0) { Log("fps: no frames"); return; }
        double secs = (DateTime.UtcNow - fpsStart).TotalSeconds;
        double sum = 0; foreach (double d in f) sum += d;
        var sorted = f.OrderBy(d => d).ToList();
        double Pct(double q) => sorted[Math.Min(sorted.Count - 1, (int)(q * sorted.Count))];
        var ents = capi.World.LoadedEntities?.Count ?? 0;
        string m = string.Format(CultureInfo.InvariantCulture, "#fps {0} frames {1} fps {2:0.0} mean {3:0.0} p50 {4:0.0} p95 {5:0.0} p99 {6:0.0} max {7:0.0} entities {8}",
            fpsLabel, f.Count, f.Count / secs, sum / f.Count, Pct(0.5), Pct(0.95), Pct(0.99), sorted[sorted.Count - 1], ents);
        Log(m);
        try { File.AppendAllText(Path.Combine(dir, "chat.txt"), m + "\n"); } catch { }
    }

    public void OnRenderFrame(float deltaTime, EnumRenderStage stage)
    {
        DateTime now = DateTime.UtcNow;
        if (fpsFrames != null)
        {
            fpsFrames.Add(deltaTime * 1000.0);
            if (now >= fpsUntil) FpsReport();
        }
        try { Hold(now); } catch (Exception ex) { Log("hold error: " + ex.Message); }
        try { PumpBurst(now); } catch (Exception ex) { Log("burst error: " + ex.Message); }
        try { TrackAp(); } catch (Exception ex) { Log("track error: " + ex.Message); trackEnt = null; }
        if (pinBodyYaw is float pin)
        {
            // camyaw's pin: the overhead camera eases the body round toward its walk yaw every frame, and something resets
            // that walk yaw to the camera's, so the body is held where it was told to face until the next look
            var pe = capi.World.Player?.Entity;
            if (pe != null) { pe.WalkYaw = pin; pe.Pos.Yaw = pin; pe.BodyYaw = pin; }
        }
        if ((now - lastTick).TotalMilliseconds < 200) return;
        lastTick = now;
        try { Tick(now); }
        catch (Exception ex) { Log("tick error: " + ex); }
    }

    bool burstActive; double burstGap; DateTime burstStart;

    /// <summary>Sends the next cmdseq line when its gap is up (called every frame).</summary>
    void PumpBurst(DateTime now)
    {
        if (!burstActive || burst.Count == 0 || now < burstNext) return;
        capi.SendChatMessage(burst.Dequeue());
        burstNext = now.AddMilliseconds(burstGap);
    }

    void Recover()
    {
        if (DateTime.UtcNow < recoverMutedUntil) return;
        bool had = false;
        foreach (var g in capi.Gui.OpenedGuis.ToArray())
        {
            string name = g.GetType().Name;
            if (name == "GuiDialogEscapeMenu" || name == "GuiDialogCreateCharacter" || (name == "GuiDialogWorldMap" && !keepMap))
            {
                if (name == "GuiDialogCreateCharacter")
                {
                    var f = g.GetType().GetField("didSelect", BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public);
                    f?.SetValue(g, true);
                }
                if (g is GuiDialog d) { d.TryClose(); had = true; Log("auto-closed " + name); }
            }
        }
        if (IsPaused()) { SetPause(false); had = true; }
        if (hudHidden && HudVisible())
        {
            capi.Input.GetHotKeyByCode("togglehud")?.Handler?.Invoke(new KeyCombination());
            Log("re-hid HUD");
        }
        if (had)
        {
            Wait(500);
            if ((DateTime.UtcNow - recoverBurstStart).TotalSeconds > 20) { recoverBurstStart = DateTime.UtcNow; recoverBurst = 0; }
            if (++recoverBurst >= 3) { recoverMutedUntil = DateTime.UtcNow.AddMinutes(2); Log("escape menu keeps reopening: leaving it alone for 2 minutes"); }
        }
    }

    void Tick(DateTime now)
    {
        var e = capi.World?.Player?.Entity;
        if (e == null) return;

        Recover();

        if (retakeAt != DateTime.MinValue && now >= retakeAt)
        {
            retakeAt = DateTime.MinValue;
            capi.Input.GetHotKeyByCode(pendingKey)?.Handler?.Invoke(new KeyCombination());
            shotAt = DateTime.UtcNow;
        }
        if (pendingShot != null && retakeAt == DateTime.MinValue && (now - shotAt).TotalMilliseconds > 2500)
        {
            if (shotFailed)
            {
                shotFailed = false;
                if (++shotTries <= 3)
                {
                    Log($"shot {pendingShot}: the game's screenshot failed (another client wrote the same file name); retaking, try {shotTries + 1}");
                    retakeAt = DateTime.UtcNow.AddMilliseconds(300 + new Random().Next(1200));   // a random pause so two lanes do not collide again
                    shotAt = retakeAt.AddSeconds(30);   // not collected before the retake
                    return;
                }
                Log($"shot {pendingShot}: the game's screenshot failed 4 times; no file taken");
                pendingShot = null;
                ReleaseShotLock();
                return;
            }
            try
            {
                var newest = new DirectoryInfo(GamePaths.Screenshots).GetFiles("*.png").OrderByDescending(f => f.LastWriteTimeUtc).FirstOrDefault();
                if (newest != null && newest.LastWriteTimeUtc > shotAt.AddSeconds(-1))
                {
                    string dest = Path.Combine(dir, pendingShot + ".png");
                    if (File.Exists(dest)) File.Delete(dest);
                    newest.MoveTo(dest);
                    Log($"shot {pendingShot} <- {newest.Name}");
                }
                else Log($"shot {pendingShot}: no fresh screenshot file found");
            }
            catch (Exception ex) { Log("shot move failed: " + ex.Message); }
            pendingShot = null;
            ReleaseShotLock();
        }

        if (now < waitUntil || pendingShot != null) return;

        if (condition != null)
        {
            if (condition())
            {
                Log($"  {conditionName}: met");
                var act = onConditionMet; condition = null; onConditionMet = null;
                act?.Invoke();
                if (condition != null) return;   // the action started another wait (freeze): the next command waits for it too
            }
            else if (now > conditionTimeout)
            {
                Log($"  {conditionName}: TIMEOUT");
                condition = null; onConditionMet = null;
            }
            else return;
            if (now < waitUntil) return;
        }

        string cmdFile = Path.Combine(dir, "commands.txt");
        if (!File.Exists(cmdFile)) return;
        string[] lines;
        try { lines = File.ReadAllLines(cmdFile); } catch { return; }
        if (done >= lines.Length) return;
        string line = lines[done++].Trim();
        if (line.Length == 0 || line.StartsWith("#")) { Status(); return; }
        Log("> " + line);
        try { Run(line, e); }
        catch (Exception ex) { Log("error: " + ex); }
        Status();
    }

    static double D(string s) => double.Parse(s, CultureInfo.InvariantCulture);
    /// <summary>The compass heading the player looks along (0 north, 90 east), from its yaw (the inverse of the look command).</summary>
    static double Heading(EntityPlayer e) => ((180 - e.Pos.Yaw * 180 / Math.PI) % 360 + 360) % 360;
    // Light at the camera and the floor under it, logged before every shot (log.txt line "light <name> ..."): a dark plot must name its
    // cause: overhead terrain (rain map height above the camera), a stale relight (sun low at the floor, high at the camera), a
    // different time or sun, or the ambient (scene brightness, fog) tint
    string LightLine()
    {
        var e = capi.World.Player.Entity; var ba = capi.World.BlockAccessor; var cal = capi.World.Calendar;
        int x = (int)Math.Floor(e.Pos.X), y = (int)Math.Floor(e.Pos.Y), z = (int)Math.Floor(e.Pos.Z);
        var cam = new BlockPos(x, y + 1, z); var floor = new BlockPos(x, y - 1, z);
        string L(BlockPos q) => string.Format(CultureInfo.InvariantCulture, "sun {0} block {1} max {2} tod {3}",
            ba.GetLightLevel(q, EnumLightLevelType.OnlySunLight), ba.GetLightLevel(q, EnumLightLevelType.OnlyBlockLight),
            ba.GetLightLevel(q, EnumLightLevelType.MaxLight), ba.GetLightLevel(q, EnumLightLevelType.TimeOfDaySunLight));
        int rain = ba.GetRainMapHeightAt(x, z);
        string amb = "";
        try
        {
            var am = capi.Ambient;   // the blended values are what the frame is lit with (the weather's mix), not the Base layer
            var ac = am.BlendedAmbientColor;
            amb = string.Format(CultureInfo.InvariantCulture, " | blended scene {0:0.00} ambient {1:0.00},{2:0.00},{3:0.00} fogbright {4:0.00} fogdens {5:0.0000} cloudbright {6:0.00} clouddens {7:0.00} | base scene {8:0.00}",
                am.BlendedSceneBrightness, ac[0], ac[1], ac[2], am.BlendedFogBrightness, am.BlendedFogDensity, am.BlendedCloudBrightness, am.BlendedCloudDensity, am.Base.SceneBrightness.Value);
        }
        catch (Exception ex) { amb = " | ambient failed: " + ex.Message; }
        return string.Format(CultureInfo.InvariantCulture,
            "at {0} {1} {2} | camera: {3} | floor ({4}): {5} | rainmap {6} skyexposed {7} overhead {8} | hour {9:0.00} daylight {10:0.00} sun {11} | {12}{13}",
            x, y, z, L(cam), y - 1, L(floor), rain, rain <= y, Math.Max(0, rain - y), cal.HourOfDay, cal.GetDayLightStrength(e.Pos.X, e.Pos.Z),
            cal.SunPositionNormalized, ba.GetBlock(floor).Code, amb);
    }

    void Wait(int ms) => waitUntil = DateTime.UtcNow.AddMilliseconds(ms);

    FileStream shotLock;

    bool TryShotLock()
    {
        try
        {
            Directory.CreateDirectory(GamePaths.Screenshots);
            shotLock = new FileStream(Path.Combine(GamePaths.Screenshots, "shotbot.lock"), FileMode.OpenOrCreate, FileAccess.ReadWrite,
                FileShare.None, 1, FileOptions.DeleteOnClose);
            return true;
        }
        catch { shotLock = null; return false; }
    }

    void ReleaseShotLock()
    {
        try { shotLock?.Dispose(); } catch { }
        shotLock = null;
    }

    // Turns the player to a compass heading and pitch (degrees). The client keeps its own mouse yaw/pitch and writes them
    // into the entity every frame. Pitch runs from ~91 deg (straight up) through 180 (level) to ~269 (straight down). Compass
    // heading h is yaw pi - h (checked against the layout harness on 2026-10-13; the -h used before looked the opposite way).
    void Face(EntityPlayer e, double heading, double pitchDeg)
    {
        trackEnt = null;
        float yaw = GameMath.Mod((float)(Math.PI - heading * Math.PI / 180), (float)(Math.PI * 2));
        float pitch = (float)(Math.PI - pitchDeg * Math.PI / 180);
        capi.Input.MouseYaw = yaw; capi.Input.MousePitch = pitch;
        e.Pos.Yaw = yaw; e.Pos.Pitch = pitch;
        e.BodyYaw = yaw; e.BodyYawServer = yaw;
        e.Pos.HeadYaw = 0; e.Pos.HeadPitch = 0;
        pinBodyYaw = null;
    }

    void WaitFor(string name, Func<bool> cond, int timeoutMs, Action then = null)
    {
        conditionName = name; condition = cond; conditionTimeout = DateTime.UtcNow.AddMilliseconds(timeoutMs); onConditionMet = then;
    }

    bool ChunksLoaded(int radius)
    {
        var e = capi.World.Player.Entity;
        var ba = capi.World.BlockAccessor;
        int y = (int)e.Pos.Y;
        for (int dz = -radius; dz <= radius; dz += 32)
            for (int dx = -radius; dx <= radius; dx += 32)
                if (ba.GetChunkAtBlockPos((int)e.Pos.X + dx, y, (int)e.Pos.Z + dz) == null) return false;
        return true;
    }

    void CloseGuis()
    {
        foreach (var g in capi.Gui.OpenedGuis.ToArray())
        {
            string name = g.GetType().Name;
            if (name == "GuiDialogCreateCharacter")
            {
                var f = g.GetType().GetField("didSelect", BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public);
                if (f != null) f.SetValue(g, true);
            }
            if (g is GuiDialog d && !(name.StartsWith("Hud")))
            {
                d.TryClose();
                Log("closed " + name);
            }
        }
    }

    void SetPause(bool paused)
    {
        var m = capi.World.GetType().GetMethod("PauseGame", BindingFlags.Instance | BindingFlags.Public);
        if (m == null) { Log("PauseGame not found on " + capi.World.GetType().Name); return; }
        m.Invoke(capi.World, new object[] { paused });
        Log("pause " + paused);
    }

    void Teleport(double x, double y, double z)
    {
        capi.SendChatMessage(string.Format(CultureInfo.InvariantCulture, "/tp ={0} ={1} ={2}", x, y, z));
        var e = capi.World.Player.Entity;
        WaitFor("arrive", () => Math.Abs(e.Pos.X - x) < 2 && Math.Abs(e.Pos.Z - z) < 2 && Math.Abs(e.Pos.Y - y) < 3, 20000, () => Wait(300));
    }

    // ---- orbit helpers: the facing candidates of an entity, and the place-then-aim step (see the orbit verb)
    static double? RenderYaw(Vintagestory.API.Common.Entities.Entity t)
    {
        // the drawn body yaw of the creature renderer; private fields of base classes are only found walking the hierarchy
        // (run 2675 found none on the concrete type)
        object r = t.Properties?.Client?.Renderer;
        if (r == null) return null;
        var bf = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.DeclaredOnly;
        for (var ty = r.GetType(); ty != null && ty != typeof(object); ty = ty.BaseType)
            foreach (var name in new[] { "bodyYaw", "BodyYaw", "bodyYawLerped", "curBodyYaw" })
            {
                var f = ty.GetField(name, bf);
                if (f != null && f.FieldType == typeof(float)) return (float)f.GetValue(r);
            }
        return null;
    }

    bool rendererLogged;
    void LogRendererYaws(Vintagestory.API.Common.Entities.Entity t)
    {
        // once a run: every yaw-like member of the creature renderer (for the next calibration: "bodyYaw" was not found in 2675)
        if (rendererLogged) return;
        rendererLogged = true;
        object r = t.Properties?.Client?.Renderer;
        if (r == null) { Log("renderer: none"); return; }
        var bf = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance;
        var parts = new System.Collections.Generic.List<string>();
        for (var ty = r.GetType(); ty != null && ty != typeof(object); ty = ty.BaseType)
        {
            foreach (var f in ty.GetFields(bf | BindingFlags.DeclaredOnly))
                if (f.Name.IndexOf("yaw", StringComparison.OrdinalIgnoreCase) >= 0 || f.Name.IndexOf("rot", StringComparison.OrdinalIgnoreCase) >= 0)
                    parts.Add(ty.Name + "." + f.Name + "=" + Convert.ToString(f.GetValue(r), CultureInfo.InvariantCulture));
            foreach (var pr in ty.GetProperties(bf | BindingFlags.DeclaredOnly))
                if (pr.Name.IndexOf("yaw", StringComparison.OrdinalIgnoreCase) >= 0 && pr.GetIndexParameters().Length == 0)
                    try { parts.Add(ty.Name + "." + pr.Name + "=" + Convert.ToString(pr.GetValue(r), CultureInfo.InvariantCulture)); } catch { }
        }
        Log("renderer " + r.GetType().FullName + ": " + string.Join(", ", parts));
    }

    static double Facing(Vintagestory.API.Common.Entities.Entity t, string src)
    {
        if (src == "render" && RenderYaw(t) is double ry) return ry;
        if (src == "body" && t is EntityAgent ag) return ag.BodyYaw;
        return t.Pos.Yaw;
    }

    string Yaws(Vintagestory.API.Common.Entities.Entity t) => string.Format(CultureInfo.InvariantCulture, "pos {0:0} body {1} render {2}",
        t.Pos.Yaw * 180 / Math.PI, t is EntityAgent ag ? (ag.BodyYaw * 180 / Math.PI).ToString("0", CultureInfo.InvariantCulture) : "-",
        RenderYaw(t) is double r ? (r * 180 / Math.PI).ToString("0", CultureInfo.InvariantCulture) : "-");

    /// <summary>The cells of a square ring of half size r round the player's block, with the fence shape that joins them
    /// (as fauna_pens.py ring: north is -z).</summary>
    static System.Collections.Generic.IEnumerable<(int, int, string)> RingCells(int r)
    {
        for (int x = -r; x <= r; x++)
            for (int z = -r; z <= r; z++)
            {
                if (Math.Abs(x) != r && Math.Abs(z) != r) continue;
                bool n = z == -r, s = z == r, w = x == -r, ea = x == r;
                string t = n && w ? "es" : n && ea ? "sw" : s && w ? "ne" : s && ea ? "nw" : (n || s) ? "ew" : "ns";
                yield return (x, z, t);
            }
    }

    void OrbitPlace(EntityPlayer e, Vintagestory.API.Common.Entities.Entity tgt, double dist, double ang, double h, string src, int tries)
    {
        double fy = Facing(tgt, src);
        double tx = tgt.Pos.X + Math.Sin(fy + ang) * dist, ty = tgt.Pos.Y + h, tz = tgt.Pos.Z + Math.Cos(fy + ang) * dist;
        if (penIn > 0)
        {
            // keep the camera inside the pen walls: else the mirror angle (the other broadside, the other three-quarter front),
            // else the point pulled in along the line to the animal until it is inside
            double lim = penIn - 0.45;
            System.Func<double, double, bool> inside = (x, z) => Math.Abs(x - penX) <= lim && Math.Abs(z - penZ) <= lim;
            if (!inside(tx, tz))
            {
                double mx = tgt.Pos.X + Math.Sin(fy - ang) * dist, mz = tgt.Pos.Z + Math.Cos(fy - ang) * dist;
                if (inside(mx, mz)) { tx = mx; tz = mz; Log("orbit: the other side keeps the camera inside the pen"); }
                else
                {
                    double k = 1;
                    while (k > 0.3 && !inside(tgt.Pos.X + (tx - tgt.Pos.X) * k, tgt.Pos.Z + (tz - tgt.Pos.Z) * k)) k -= 0.05;
                    tx = tgt.Pos.X + (tx - tgt.Pos.X) * k; tz = tgt.Pos.Z + (tz - tgt.Pos.Z) * k;
                    Log(string.Format(CultureInfo.InvariantCulture, "orbit: pulled in to {0:0.0} blocks to stay inside the pen", dist * k));
                }
            }
        }
        capi.SendChatMessage(string.Format(CultureInfo.InvariantCulture, "/tp ={0} ={1} ={2}", tx, ty, tz));
        Log(string.Format(CultureInfo.InvariantCulture, "orbit {0}: facing ({1}) {2:0} deg [{3}], camera to {4:0} deg round it at {5:0.0} blocks",
            tgt.Code, src, fy * 180 / Math.PI, Yaws(tgt), ang * 180 / Math.PI, dist));
        // calibration (run 2675, static corpses): 0 = a front view, 90 broadside, 180 rear, 270 the other broadside, so the (sin, cos)
        // of Pos.Yaw holds; live animals missed in 62048 because the drawn body lags behind Pos.Yaw while one turns. So the aim
        // waits 0.8 s after the arrival and places the camera again if the yaw moved more than 15 degrees meanwhile
        DateTime settle = DateTime.MaxValue;
        WaitFor("arrive", () =>
        {
            bool there = Math.Abs(e.Pos.X - tx) < 0.6 && Math.Abs(e.Pos.Z - tz) < 0.6 && Math.Abs(e.Pos.Y - ty) < 1.5;
            if (there && settle == DateTime.MaxValue) settle = DateTime.UtcNow.AddMilliseconds(800);
            return there && DateTime.UtcNow >= settle;
        }, 20000, () =>
        {
            if (tries == 0) LogRendererYaws(tgt);
            double turned = Math.Abs(GameMath.AngleRadDistance((float)fy, (float)Facing(tgt, src))) * 180 / Math.PI;
            if (turned > 15 && tries < 3)
            {
                Log(string.Format(CultureInfo.InvariantCulture, "orbit: {0} turned {1:0} deg, placing again", tgt.Code, turned));
                OrbitPlace(e, tgt, dist, ang, h, src, tries + 1);
                return;
            }
            Vec3d eye = e.Pos.XYZ.Add(0, e.LocalEyePos.Y, 0);
            // aim a little ahead of the hitbox centre along the facing: long animals (the cougar with its tail) carry most of the
            // body in front of it, and 26121's three-quarter fronts cut off the head
            double fyNow = Facing(tgt, src);
            Vec3d at = tgt.Pos.XYZ.Add(Math.Sin(fyNow) * 0.3, tgt.SelectionBox.Y2 / 2, Math.Cos(fyNow) * 0.3);
            double dx = at.X - eye.X, dy = at.Y - eye.Y, dz = at.Z - eye.Z;
            float yaw = GameMath.Mod((float)(Math.PI - Math.Atan2(dx, -dz)), (float)(Math.PI * 2));
            float pitch = (float)(Math.PI - Math.Atan2(dy, Math.Sqrt(dx * dx + dz * dz)));
            capi.Input.MouseYaw = yaw; capi.Input.MousePitch = pitch;
            e.Pos.Yaw = yaw; e.Pos.Pitch = pitch;
            e.BodyYaw = yaw; e.BodyYawServer = yaw;
            e.Pos.HeadYaw = 0; e.Pos.HeadPitch = 0;
            Log(string.Format(CultureInfo.InvariantCulture, "orbit aim: {0} at {1:0.0} blocks [{2}]", tgt.Code, Math.Sqrt(dx * dx + dy * dy + dz * dz), Yaws(tgt)));
            Wait(400);
        });
    }

    void Run(string line, EntityPlayer e)
    {
        string[] p = line.Split(' ', StringSplitOptions.RemoveEmptyEntries);
        switch (p[0])
        {
            case "cmd":
                chatAtCmd = chatLines;
                capi.SendChatMessage(line.Substring(4));
                Wait(600);
                break;
            case "cmdseq":
            {
                double gap = D(p[1]);
                string rest = line.Substring(line.IndexOf(p[1], 6, StringComparison.Ordinal) + p[1].Length);
                burst.Clear();
                foreach (var c in rest.Split(new[] { "||" }, StringSplitOptions.RemoveEmptyEntries)) burst.Enqueue(c.Trim());
                int n = burst.Count;
                chatAtCmd = chatLines;
                burstNext = DateTime.MinValue; burstGap = gap; burstStart = DateTime.UtcNow; burstActive = true;
                // the lines go out from PumpBurst, every frame (Tick runs every 200 ms: cmdseq 40 measured 270 ms per line)
                WaitFor("cmdseq (" + n + " lines)", () =>
                {
                    if (burst.Count > 0) return false;
                    if (burstActive)
                    {
                        burstActive = false;
                        Log(string.Format(CultureInfo.InvariantCulture, "cmdseq: {0} lines in {1:0} ms (requested gap {2} ms, {3:0} ms per line)", n,
                            (DateTime.UtcNow - burstStart).TotalMilliseconds, gap, (DateTime.UtcNow - burstStart).TotalMilliseconds / Math.Max(1, n)));
                    }
                    return true;
                }, 10000, () => Wait(100));
                break;
            }
            case "qcmd":
                chatAtCmd = chatLines;
                capi.SendChatMessage(line.Substring(5));
                Wait(100);
                break;
            case "pen":
                if (p.Length > 1 && p[1] == "off") { penIn = -1; Log("pen off"); break; }
                // the block centre under the player (setblock ~x ~y ~z rings are placed round the player's block)
                penX = Math.Floor(e.Pos.X) + 0.5; penZ = Math.Floor(e.Pos.Z) + 0.5; penIn = D(p[1]) - 1;
                Log(string.Format(CultureInfo.InvariantCulture, "pen at {0:0.0} {1:0.0}, inner half size {2:0}", penX, penZ, penIn));
                if (p.Length > 2 && p[2] != "-")
                {
                    int r = (int)D(p[1]);
                    string wood = p.Length > 3 ? p[3] : "oak";
                    burst.Clear();
                    if (p.Length > 4)
                        foreach (var cs in p[4].Split(','))
                            foreach (int y in new[] { -3, -2 })
                                foreach (var (x, z, _) in RingCells((int)D(cs)))
                                    burst.Enqueue(string.Format("/setblock game:air ~{0} ~{1} ~{2}", x, y, z));
                    foreach (var (x, z, shape) in RingCells(r))
                    {
                        burst.Enqueue(string.Format("/setblock {0} ~{1} ~-3 ~{2}", p[2], x, z));
                        burst.Enqueue(string.Format("/setblock game:woodenfence-{0}-{1}-free ~{2} ~-2 ~{3}", wood, shape, x, z));
                    }
                    int n = burst.Count;
                    burstNext = DateTime.MinValue;
                    WaitFor("pen walls (" + n + " setblocks)", () =>
                    {
                        if (burst.Count == 0) return true;
                        if (DateTime.UtcNow >= burstNext) { capi.SendChatMessage(burst.Dequeue()); burstNext = DateTime.UtcNow.AddMilliseconds(50); }
                        return false;
                    }, 120000, () => Wait(800));
                }
                break;
            case "tp":
                Teleport(D(p[1]), D(p[2]), D(p[3]));
                break;
            case "tpr":
                Teleport(D(p[1]), D(p[2]) + capi.World.SeaLevel, D(p[3]));
                break;
            case "tpground":
            {
                // tpground <x> <z> [eye height above the ground, default 0]: stands the player on the ground in any world (vanilla
                // worlds have no /rw tp): goes high, waits for the column, then the topmost block that is not air, leaves, wood or
                // plant (so under a canopy, on the forest floor)
                double gx = D(p[1]), gz = D(p[2]), above = p.Length > 3 ? D(p[3]) : 0;
                var ba = capi.World.BlockAccessor;
                Teleport(gx, ba.MapSizeY - 20, gz);
                var col = new BlockPos((int)Math.Floor(gx), 1, (int)Math.Floor(gz));
                WaitFor("ground column", () => ba.GetChunkAtBlockPos(col.X, 1, col.Z) != null && ba.GetChunkAtBlockPos(col.X, ba.MapSizeY - 20, col.Z) != null, 60000, () => Wait(500));
                Wait(1500);
                int gy = -1;
                for (int y = ba.MapSizeY - 2; y > 0; y--)
                {
                    col.Y = y;
                    var m = ba.GetBlock(col, BlockLayersAccess.FluidOrSolid).BlockMaterial;
                    if (m != EnumBlockMaterial.Air && m != EnumBlockMaterial.Leaves && m != EnumBlockMaterial.Wood && m != EnumBlockMaterial.Plant) { gy = y; break; }
                }
                if (gy < 0) { Log("tpground: no ground at " + gx + " " + gz); break; }
                Log("tpground: ground at y " + gy + " (" + ba.GetBlock(col.Set(col.X, gy, col.Z), BlockLayersAccess.FluidOrSolid).Code + ")");
                Teleport(gx, gy + 1 + above, gz);
                break;
            }
            case "lookreply":
            {
                // Looks the way the last command's reply named ("... look <heading> <pitch>", e.g. /rw zoo tp): for spots
                // whose facing the scenario cannot know. An optional pitch overrides the reply's.
                int seen = chatAtCmd;
                double? pitchArg = p.Length > 1 ? D(p[1]) : null;
                WaitFor("a reply naming a view", () => lookLine > seen, 5000, () =>
                {
                    if (lookLine <= seen) { Log("lookreply: no reply named a view"); Wait(150); return; }
                    double ph = lookH, pp = pitchArg ?? lookP;
                    Log(string.Format(CultureInfo.InvariantCulture, "lookreply: look {0:0} {1:0}", ph, pp));
                    Face(e, ph, pp);
                    Wait(150);
                });
                break;
            }
            case "look":
                Face(e, D(p[1]), D(p[2]));
                Wait(150);
                break;
            case "camyaw":
            {
                trackEnt = null;
                // Turns only the camera (heading, pitch as for look), leaving the body as it faces: in the overhead camera
                // (hotkey cyclecamera twice from first person) the body turns toward its walk yaw, so that is pinned to
                // where it faces now, and the camera can come round to its front (worn clothing seen from the front)
                float yaw = GameMath.Mod((float)(Math.PI - D(p[1]) * Math.PI / 180), (float)(Math.PI * 2));
                float pitch = (float)(Math.PI - D(p[2]) * Math.PI / 180);
                e.WalkYaw = e.Pos.Yaw;
                if (p.Length > 3) pinBodyYaw = GameMath.Mod((float)(Math.PI - D(p[3]) * Math.PI / 180), (float)(Math.PI * 2));
                capi.Input.MouseYaw = yaw; capi.Input.MousePitch = pitch;
                Wait(150);
                break;
            }
            case "approach":
            {
                // Teleports to dist blocks (default 3) from the nearest entity (not a player) whose code contains the text, on the near side, on its floor
                Vintagestory.API.Common.Entities.Entity target = capi.World.GetEntitiesAround(e.Pos.XYZ, 64, 64, x => x is not EntityPlayer && x.Code != null && x.Code.Path.Contains(p[1]))
                    .OrderBy(x => x.Pos.XYZ.DistanceTo(e.Pos.XYZ)).FirstOrDefault();
                if (target == null) { Log("approach " + p[1] + ": none within 64"); break; }
                double dist = p.Length > 2 ? D(p[2]) : 3;
                double ax = e.Pos.X - target.Pos.X, az = e.Pos.Z - target.Pos.Z, len = Math.Max(0.01, Math.Sqrt(ax * ax + az * az));
                Teleport(target.Pos.X + ax / len * dist, target.Pos.Y, target.Pos.Z + az / len * dist);
                Log(string.Format(CultureInfo.InvariantCulture, "approach {0}: {1} from {2:0.0} to {3:0.0} blocks", p[1], target.Code, len, dist));
                break;
            }
            case "lookat":
            {
                trackEnt = null;
                // Turns to the nearest loaded entity (not a player) whose code contains the text, within 64 blocks
                Vec3d eye = e.Pos.XYZ.Add(0, e.LocalEyePos.Y, 0);
                Vintagestory.API.Common.Entities.Entity target = capi.World.GetEntitiesAround(eye, 64, 64, x => x is not EntityPlayer && x.Code != null && x.Code.Path.Contains(p[1]))
                    .OrderBy(x => x.Pos.XYZ.DistanceTo(eye)).FirstOrDefault();
                if (target == null) { Log("lookat " + p[1] + ": none within 64"); break; }
                Vec3d at = target.Pos.XYZ.Add(0, target.SelectionBox.Y2 / 2, 0);
                double dx = at.X - eye.X, dy = at.Y - eye.Y, dz = at.Z - eye.Z;
                float yaw = GameMath.Mod((float)(Math.PI - Math.Atan2(dx, -dz)), (float)(Math.PI * 2));
                float pitch = (float)(Math.PI - Math.Atan2(dy, Math.Sqrt(dx * dx + dz * dz)));
                capi.Input.MouseYaw = yaw; capi.Input.MousePitch = pitch;
                e.Pos.Yaw = yaw; e.Pos.Pitch = pitch;
                e.BodyYaw = yaw; e.BodyYawServer = yaw;
                e.Pos.HeadYaw = 0; e.Pos.HeadPitch = 0;
                Log(string.Format(CultureInfo.InvariantCulture, "lookat {0}: {1} at {2:0.0} blocks", p[1], target.Code, Math.Sqrt(dx * dx + dy * dy + dz * dz)));
                Wait(150);
                break;
            }
            case "orbit":
            {
                trackEnt = null;
                // orbit <text> <dist> <angle> [height] [src]: teleports (flying) to dist blocks from the nearest entity whose code
                // contains the text, at angle degrees round from its face (0 in front of its nose, 90 broadside, 45 a three-quarter
                // front), the feet height blocks above its feet (default 1.8), and once arrived looks at it. src picks the facing:
                // pos (Pos.Yaw, default), body (EntityAgent.BodyYaw) or render (the shape renderer's drawn body yaw); every orbit
                // logs all three so the convention can be calibrated (equids run 62048: Pos.Yaw with (sin, cos) gave a rear view for
                // "90" on the elk and front three-quarters on horses). The aim waits for the arrival (WaitFor does not block) and
                // re-reads the animal: if it turned more than 30 degrees the camera is placed again (twice at most).
                // living ones only: the corpses that earlier runs' kill steps left in the world drew the camera in 18650
                Vintagestory.API.Common.Entities.Entity target = capi.World.GetEntitiesAround(e.Pos.XYZ, 64, 64, x => x is not EntityPlayer && x.Alive && x.Code != null && x.Code.Path.Contains(p[1]))
                    .OrderBy(x => x.Pos.XYZ.DistanceTo(e.Pos.XYZ)).FirstOrDefault();
                if (target == null) { Log("orbit " + p[1] + ": none within 64"); break; }
                double dist = p.Length > 2 ? D(p[2]) : 5, ang = p.Length > 3 ? D(p[3]) * Math.PI / 180 : Math.PI / 2, h = p.Length > 4 ? D(p[4]) : 1.8;
                string src = p.Length > 5 ? p[5] : "pos";
                if (penIn > 0 && Math.Max(Math.Abs(target.Pos.X - penX), Math.Abs(target.Pos.Z - penZ)) < penIn + 3)
                {
                    // canids run 14304: the animals kept to the rail and the camera landed outside the wall. Teleport the animal back
                    // to the pen centre first (the nearest of its type within 24 blocks of the player), then place the camera
                    // run 18650: type=*path matched only the game domain (wolf, fox moved; coyote, cougar, seals did not): the full
                    // code now. The animal's AI is removed first (rmbh taskai: it no longer walks off or turns to the wall), then it
                    // is teleported and its walk and run animations stopped
                    var tgt = target;
                    // alive=true: run 26121 moved a corpse from an earlier run (the nearest match) and left the live coyote at the wall
                    string sel = string.Format(CultureInfo.InvariantCulture, "e[type={0},range=24,alive=true]", tgt.Code);
                    capi.SendChatMessage("/entity cmd " + sel + " rmbh taskai");
                    // a block up and let it drop: the floors of old runs' pens have steps, and in 22434 the Steller teleported at its
                    // own height into a centre a block higher sat half inside the floor (a tent of a chest, head down, no flippers)
                    capi.SendChatMessage(string.Format(CultureInfo.InvariantCulture, "/tp {0} ={1} ={2} ={3}", sel, penX, tgt.Pos.Y + 1.1, penZ));
                    // every animation but idle stopped (26121: the canids froze mid-sniff, heads down at the ground); the codes are the
                    // usual movement and idle variants plus whatever the client sees playing on it
                    var stop = new System.Collections.Generic.HashSet<string> { "walk", "run", "trot", "canter", "sniff", "eat", "sit", "lie", "sleep", "rest", "howl", "bark", "stand", "swim", "swimfast", "hurt", "attack" };
                    try { foreach (var k in tgt.AnimManager.ActiveAnimationsByAnimCode.Keys) stop.Add(k); } catch { }
                    stop.Remove("idle");
                    foreach (var code in stop) capi.SendChatMessage("/entity cmd " + sel + " stopanim " + code);
                    Log("orbit: " + tgt.Code + " frozen, animations but idle stopped, back to the pen centre");
                    DateTime t0 = DateTime.UtcNow;
                    WaitFor("recentre", () => (Math.Abs(tgt.Pos.X - penX) < 1.2 && Math.Abs(tgt.Pos.Z - penZ) < 1.2 && (DateTime.UtcNow - t0).TotalMilliseconds > 1500)
                        || (DateTime.UtcNow - t0).TotalMilliseconds > 3500, 4500, () => OrbitPlace(e, tgt, dist, ang, h, src, 0));
                    break;
                }
                OrbitPlace(e, target, dist, ang, h, src, 0);
                break;
            }
            case "movewait":
            {
                // waits until something (a goto, a threshold) has moved the player more than 50 blocks
                double sx = e.Pos.X, sz = e.Pos.Z;
                WaitFor("moved", () => Math.Abs(e.Pos.X - sx) + Math.Abs(e.Pos.Z - sz) > 50, 60000, () => Wait(500));
                break;
            }
            case "ready":
            {
                int radius = p.Length > 1 ? (int)D(p[1]) : 64;
                WaitFor($"chunks within {radius}", () => ChunksLoaded(radius), 60000, () => Wait(2500));
                break;
            }
            case "fov":
                capi.Settings.Int["fieldOfView"] = (int)D(p[1]);
                break;
            case "setbool":
                // setbool <client setting> true|false, e.g. immersiveFpMode false (the classic first-person hand)
                capi.Settings.Bool[p[1]] = p[2] == "true";
                Log("setbool " + p[1] + " = " + capi.Settings.Bool[p[1]]);
                break;
            case "setint":
                // setint|setfloat <client setting> <value>, e.g. setfloat sepiaLevel 0.2
                capi.Settings.Int[p[1]] = (int)D(p[2]);
                Log("setint " + p[1] + " = " + capi.Settings.Int[p[1]]);
                break;
            case "setfloat":
                capi.Settings.Float[p[1]] = (float)D(p[2]);
                Log("setfloat " + p[1] + " = " + capi.Settings.Float[p[1]]);
                break;
            case "nudge":
            {
                // nudge <forward> <right> <up>: moves the camera that many blocks along its own heading (level), for framing
                double hd = Heading(e) * Math.PI / 180, f = D(p[1]), r = p.Length > 2 ? D(p[2]) : 0, u = p.Length > 3 ? D(p[3]) : 0;
                Teleport(e.Pos.X + f * Math.Sin(hd) + r * Math.Cos(hd), e.Pos.Y + u, e.Pos.Z - f * Math.Cos(hd) + r * Math.Sin(hd));
                break;
            }
            case "vd":
                capi.Settings.Int["viewDistance"] = (int)D(p[1]);
                break;
            case "hud":
            {
                bool want = p[1] == "off";
                hudHidden = want;
                if (want == HudVisible())
                    capi.Input.GetHotKeyByCode("togglehud")?.Handler?.Invoke(new KeyCombination());
                break;
            }
            case "keepmap":
                keepMap = p[1] == "on";
                break;
            case "hotkey":
                // hotkey <code>: runs a game hotkey's handler (e.g. worldmaphud, the minimap)
                Log("hotkey " + p[1] + ": " + (capi.Input.GetHotKeyByCode(p[1])?.Handler?.Invoke(new KeyCombination()) ?? false));
                Wait(500);
                break;
            case "closeguis":
                CloseGuis();
                Wait(300);
                break;
            case "pause":
                SetPause(p[1] == "on");
                Wait(300);
                break;
            case "respawn":
            {
                // Presses the Respawn button of the death dialog (the player stays dead until someone does)
                foreach (var g in capi.Gui.OpenedGuis.ToArray())
                {
                    if (g.GetType().Name != "GuiDialogDead") continue;
                    var m = g.GetType().GetMethod("OnRespawn", BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public);
                    Log("respawn: " + (m == null ? "no OnRespawn" : "pressed"));
                    m?.Invoke(g, null);
                }
                Wait(500);
                break;
            }
            case "handbook":
            {
                // handbook            opens the handbook
                // handbook <code>     opens a page of it (the handbook has to have been opened once)
                var hb = capi.ModLoader.Systems.FirstOrDefault(m => m.GetType().Name == "ModSystemSurvivalHandbook");
                var dlg = hb?.GetType().GetField("dialog", BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public)?.GetValue(hb) as GuiDialog;
                if (dlg == null) { Log("handbook: dialog not found"); break; }
                if (!dlg.IsOpened()) { dlg.TryOpen(); Wait(2500); }
                if (p.Length > 1)
                {
                    var open = dlg.GetType().GetMethod("OpenDetailPageFor", BindingFlags.Instance | BindingFlags.Public);
                    Log("handbook page " + p[1] + ": " + (open == null ? "no OpenDetailPageFor" : open.Invoke(dlg, new object[] { p[1] })));
                    Wait(1500);
                }
                break;
            }
            case "hbscroll":
            {
                var hb = capi.ModLoader.Systems.FirstOrDefault(m => m.GetType().Name == "ModSystemSurvivalHandbook");
                var dlg = hb?.GetType().GetField("dialog", BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public)?.GetValue(hb);
                const BindingFlags any = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;
                var t = dlg?.GetType();
                while (t != null && t.GetField("detailViewGui", any) == null) t = t.BaseType;
                if (dlg == null || t == null || p.Length < 2) { Log("hbscroll: no dialog or no fraction"); break; }
                double frac = double.Parse(p[1], CultureInfo.InvariantCulture);
                var gui = (GuiComposer)t.GetField("detailViewGui", any).GetValue(dlg);
                var bar = gui.GetScrollbar("scrollbar");
                var list = Convert.ToSingle(t.GetField("listHeight", any)?.GetValue(dlg) ?? 500);
                var h = Convert.ToSingle(gui.GetRichtext("richtext").Bounds.fixedHeight);
                float y = (float)(frac * Math.Max(0, h - list));
                bar.CurrentYPosition = y;
                t.GetMethod("OnNewScrollbarvalueDetailPage", any).Invoke(dlg, new object[] { y });
                Log("hbscroll " + frac + ": y=" + y + " of " + h);
                Wait(1500);
                break;
            }
            case "guiclick":
            case "guitext":
            case "guitab":
            {
                // guiclick <dialog class> <button text...>: presses a text button of an open dialog, as a click would
                // guitext <dialog class> <input key> <text...>: types into a text input (its change handler runs)
                // guitab <dialog class> <tabs key> <index>: picks a tab of a horizontal tab strip
                var dlg = capi.Gui.OpenedGuis.OfType<GuiDialog>().FirstOrDefault(g => g.GetType().Name == p[1]);
                if (dlg == null) { Log(p[0] + ": no open dialog " + p[1]); break; }
                string rest = string.Join(" ", p.Skip(p[0] == "guiclick" ? 2 : 3));
                bool done = false;
                foreach (var comp in dlg.Composers.Values)
                {
                    if (p[0] == "guitext") { var ti = comp.GetTextInput(p[2]); if (ti != null) { ti.SetValue(rest); done = true; break; } continue; }
                    if (p[0] == "guitab") { var tabs = comp.GetHorizontalTabs(p[2]); if (tabs != null) { tabs.SetValue(int.Parse(p[3]), true); done = true; break; } continue; }
                    var elems = typeof(GuiComposer).GetField("interactiveElements", BindingFlags.Instance | BindingFlags.NonPublic)?.GetValue(comp)
                        as System.Collections.Generic.Dictionary<string, GuiElement>;
                    var button = elems?.Values.OfType<GuiElementTextButton>().FirstOrDefault(b => b.Text == rest);
                    if (button == null)
                    {
                        // a toggle button (AddTextToggleButtons): pressed on, its handler run as a click would
                        var toggle = elems?.Values.OfType<GuiElementToggleButton>().FirstOrDefault(t =>
                            typeof(GuiElementToggleButton).GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)
                                .Any(f => f.FieldType == typeof(string) && (f.GetValue(t) as string) == rest));
                        var handler = toggle == null ? null : typeof(GuiElementToggleButton).GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)
                            .FirstOrDefault(f => f.FieldType == typeof(Action<bool>))?.GetValue(toggle) as Action<bool>;
                        if (handler == null) continue;
                        toggle.SetValue(true);
                        handler(true);
                        done = true;
                        break;
                    }
                    var onClick = typeof(GuiElementTextButton).GetField("onClick", BindingFlags.Instance | BindingFlags.NonPublic)?.GetValue(button) as ActionConsumable;
                    onClick?.Invoke();
                    done = onClick != null;
                    break;
                }
                Log(p[0] + " " + p[1] + " " + rest + ": " + (done ? "done" : "not found"));
                Wait(800);
                break;
            }
            case "focus":
            {
                IntPtr h = System.Diagnostics.Process.GetCurrentProcess().MainWindowHandle;
                Log("focus: " + (h == IntPtr.Zero ? "no handle" : SetForegroundWindow(h).ToString()));
                Wait(500);
                break;
            }
            case "daylight":
            {
                // A clear day whatever the weather and fog say, for an alternative shot: an ambient modifier at weight 1
                const string key = "shotbot-daylight";
                capi.Ambient.CurrentModifiers.Remove(key);
                if (p.Length < 2 || p[1] != "off")
                {
                    var day = new AmbientModifier().EnsurePopulated();
                    day.FogColor = WeightedFloatArray.New(new[] { 0.80f, 0.86f, 0.95f }, 1);
                    day.FogDensity = WeightedFloat.New(0.0012f, 1);
                    day.FogMin = WeightedFloat.New(0, 1);
                    day.FlatFogDensity = WeightedFloat.New(0, 1);
                    day.FogBrightness = WeightedFloat.New(1, 1);
                    day.SceneBrightness = WeightedFloat.New(1, 1);
                    day.CloudBrightness = WeightedFloat.New(1, 1);
                    day.CloudDensity = WeightedFloat.New(0.1f, 1);
                    capi.Ambient.CurrentModifiers[key] = day;
                }
                Wait(500);
                break;
            }
            case "slot":
            {
                // Selects a hotbar slot, e.g. one holding a lit torch (a held light lights the scene)
                var inv = capi.World.Player.InventoryManager;
                inv.ActiveHotbarSlotNumber = (int)D(p[1]);
                Log("holding " + (inv.ActiveHotbarSlot?.Itemstack?.Collectible?.Code?.ToString() ?? "nothing") + " x" + (inv.ActiveHotbarSlot?.Itemstack?.StackSize ?? 0));
                Wait(300);
                break;
            }
            case "hold":
            {
                int ms = (int)D(p[1]);
                holdKeys = p.Skip(2).Select(code => capi.Input.GetHotKeyByCode(code)?.CurrentMapping?.KeyCode ?? -1).ToArray();
                holdImmersive = capi.Settings.Bool["immersiveMouseMode"];
                capi.Settings.Bool["immersiveMouseMode"] = true;
                holdUntil = DateTime.UtcNow.AddMilliseconds(ms);
                Log("hold " + string.Join(",", p.Skip(2)) + " = keys " + string.Join(",", holdKeys) + " for " + ms + " ms");
                Wait(ms + 500);
                break;
            }
            case "use":
            {
                // use [ms] [hotkey...]: holds the right mouse button (use / place / interact) for ms (default 200) on whatever the crosshair
                // targets, with the hotkeys held too (Ctrl + right click = `use 300 sprint`). The state is re-set every frame (Hold), so
                // it lasts the whole time and the next command only starts after it.
                int ms = p.Length > 1 ? (int)D(p[1]) : 200;
                var keys = p.Skip(2).Select(code => capi.Input.GetHotKeyByCode(code)?.CurrentMapping?.KeyCode ?? -1).ToArray();
                // immersive mouse mode on: without it the unfocused rig window has no grabbed mouse and the game ignores in-world clicks
                holdImmersive ??= capi.Settings.Bool["immersiveMouseMode"];
                capi.Settings.Bool["immersiveMouseMode"] = true;
                // the keys go down first and the button 150 ms later (3 client ticks): the client sends a key change as its own packet on its
                // next game tick, so a click in the same frame reached the server without Ctrl (a saddle on MidAP mounted instead of attaching)
                int lead = keys.Length > 0 ? 150 : 0;
                holdUntil = DateTime.UtcNow.AddMilliseconds(lead + ms);
                if (keys.Length > 0) holdKeys = keys;
                else holdKeys = new[] { -1 };   // (so Hold runs, and restores the setting when the time is up)
                useFrom = DateTime.UtcNow.AddMilliseconds(lead);
                useUntil = useFrom.AddMilliseconds(ms);
                var us = capi.World.Player.InventoryManager.ActiveHotbarSlot;
                Log("use " + ms + " ms, keys " + string.Join(",", p.Skip(2)) + " (" + string.Join(",", keys) + "), holding "
                    + (us?.Itemstack == null ? "nothing" : us.Itemstack.Collectible.Code + " x" + us.Itemstack.StackSize)
                    + ", crosshair: " + (capi.World.Player.CurrentEntitySelection?.Entity?.Code?.ToString() ?? capi.World.Player.CurrentBlockSelection?.Position?.ToString() ?? "nothing")
                    + " box " + (capi.World.Player.CurrentEntitySelection?.SelectionBoxIndex.ToString() ?? "-"));
                Wait(lead + ms + 400);
                var after = capi.World.Player.InventoryManager.ActiveHotbarSlot;
                WaitFor("use done", () => DateTime.UtcNow > useUntil.AddMilliseconds(300), lead + ms + 5000, () =>
                    Log("use done, holding " + (after?.Itemstack == null ? "nothing" : after.Itemstack.Collectible.Code + " x" + after.Itemstack.StackSize)));
                break;
            }
            case "drop":
            {
                // drop [n]: the player's own drop of n single items from the active hotbar slot (the inventory manager's DropItem, as the
                // dropitem key does: the hotkey handler called with an empty key combination did nothing)
                int n = p.Length > 1 ? (int)D(p[1]) : 1;
                var inv = capi.World.Player.InventoryManager; var slot = inv.ActiveHotbarSlot;
                int before = slot?.Itemstack?.StackSize ?? 0; string code = slot?.Itemstack?.Collectible?.Code?.ToString() ?? "nothing";
                int dropped = 0;
                for (int i = 0; i < n && slot?.Itemstack != null; i++) if (inv.DropItem(slot, false)) dropped++;
                Log("drop " + n + ": " + code + " " + before + " -> " + (slot?.Itemstack?.StackSize ?? 0) + " (" + dropped + " drops sent)");
                Wait(500);
                break;
            }
            case "lookatap":
            {
                // lookatap text AP: aims at the centre of the named attachment point's selection box of the nearest matching entity
                if (p.Length < 3) { Log("lookatap: needs text and an attachment point code"); break; }
                Vec3d eye = e.Pos.XYZ.Add(0, e.LocalEyePos.Y, 0);
                var target = capi.World.GetEntitiesAround(eye, 64, 64, x => x is not EntityPlayer && x.Code != null && x.Code.Path.Contains(p[1]))
                    .OrderBy(x => x.Pos.XYZ.DistanceTo(eye)).FirstOrDefault();
                if (target == null) { Log("lookatap " + p[1] + ": none within 64"); break; }
                object beh = target.SidedProperties?.Behaviors?.FirstOrDefault(b => b.GetType().Name == "EntityBehaviorSelectionBoxes");
                if (beh == null) { Log("lookatap " + target.Code + ": no selection-boxes behaviour"); break; }
                var boxes = beh.GetType().GetField("selectionBoxes")?.GetValue(beh) as Array;
                int idx = -1; var found = new System.Collections.Generic.List<string>();
                for (int i = 0; boxes != null && i < boxes.Length; i++)
                {
                    object apap = boxes.GetValue(i);
                    string c = (apap?.GetType().GetField("AttachPoint")?.GetValue(apap) as AttachmentPoint)?.Code;
                    found.Add(c);
                    if (idx < 0 && string.Equals(c, p[2], StringComparison.OrdinalIgnoreCase)) idx = i;
                }
                if (idx < 0) { Log("lookatap " + target.Code + ": no box " + p[2] + " (boxes: " + string.Join(",", found) + ")"); break; }
                var at = beh.GetType().GetMethod("GetCenterPosOfBox")?.Invoke(beh, new object[] { idx }) as Vec3d;
                if (at == null) { Log("lookatap: no centre for box " + idx); break; }
                double dx = at.X - eye.X, dy = at.Y - eye.Y, dz = at.Z - eye.Z;
                float yaw = GameMath.Mod((float)(Math.PI - Math.Atan2(dx, -dz)), (float)(Math.PI * 2));
                float pitch = (float)(Math.PI - Math.Atan2(dy, Math.Sqrt(dx * dx + dz * dz)));
                capi.Input.MouseYaw = yaw; capi.Input.MousePitch = pitch;
                e.Pos.Yaw = yaw; e.Pos.Pitch = pitch;
                e.BodyYaw = yaw; e.BodyYawServer = yaw;
                e.Pos.HeadYaw = 0; e.Pos.HeadPitch = 0;
                trackEnt = target; trackBeh = beh; trackIdx = idx;
                Log(string.Format(CultureInfo.InvariantCulture, "lookatap {0} {1}: box {2} centre {3:0.00} {4:0.00} {5:0.00}, {6:0.0} blocks", target.Code, p[2], idx, at.X, at.Y, at.Z, Math.Sqrt(dx * dx + dy * dy + dz * dz)));
                string apName = p[2], tcode = target.Code.ToString();
                var t0 = DateTime.UtcNow;
                WaitFor("lookatap select", () => (DateTime.UtcNow - t0).TotalMilliseconds > 400, 3000, () =>
                {
                    var sel = capi.World.Player.CurrentEntitySelection;
                    Log("lookatap " + apName + ": crosshair on " + (sel?.Entity?.Code?.ToString() ?? "nothing") + " selectionBoxIndex " + (sel?.SelectionBoxIndex.ToString() ?? "-")
                        + (sel?.SelectionBoxIndex == idx + 1 && sel.Entity?.Code?.ToString() == tcode ? "  OK (the slot's box)" : "  NOT on the slot's box (want " + (idx + 1) + ")"));
                    Wait(150);
                });
                break;
            }
            case "freeze":
            {
                Vec3d eyeF = e.Pos.XYZ.Add(0, e.LocalEyePos.Y, 0);
                var tF = capi.World.GetEntitiesAround(eyeF, 96, 96, x => x is not EntityPlayer && x.Code != null && x.Code.Path.Contains(p[1]))
                    .OrderBy(x => x.Pos.XYZ.DistanceTo(eyeF)).FirstOrDefault();
                if (tF == null) { Log("freeze " + p[1] + ": none within 96"); break; }
                // /rw freeze (the Asset Pack's RigFreeze.cs): tasks stopped, taskai removed, controls and motion cleared. Neither "rmbh taskai"
                // alone (a walking animal keeps its controls) nor "stoptask <code>" (it matches the task's optional id field, which no vanilla
                // task has) holds an animal
                burst.Clear();
                burst.Enqueue("/rw freeze " + tF.Code + " 96");
                chatAtCmd = chatLines; burstNext = DateTime.MinValue; burstGap = 30; burstStart = DateTime.UtcNow; burstActive = true;
                string fname = p[1]; var ft = tF;
                WaitFor("freeze commands", () => burst.Count == 0, 10000, () =>
                {
                    burstActive = false;
                    var t0 = DateTime.UtcNow;
                    WaitFor("freeze settle", () => (DateTime.UtcNow - t0).TotalMilliseconds > 700, 3000, () =>
                    {
                        Vec3d a = ft.Pos.XYZ.Clone(); var t1 = DateTime.UtcNow;
                        WaitFor("freeze sample", () => (DateTime.UtcNow - t1).TotalMilliseconds > 1000, 3000, () =>
                        {
                            double moved = ft.Pos.XYZ.DistanceTo(a);
                            Log(string.Format(CultureInfo.InvariantCulture, "freeze {0} ({1}): {2} (moved {3:0.00} blocks in 1 s)", fname, ft.Code, moved < 0.05 ? "STOPPED" : "STILL MOVING", moved));
                        });
                    });
                });
                break;
            }
            case "anims":
            {
                // anims text: the animations running on the nearest loaded entity whose code contains text (not a player), in one log line
                Vec3d eyeA = e.Pos.XYZ.Add(0, e.LocalEyePos.Y, 0);
                var tA = capi.World.GetEntitiesAround(eyeA, 96, 96, x => x is not EntityPlayer && x.Code != null && x.Code.Path.Contains(p[1]))
                    .OrderBy(x => x.Pos.XYZ.DistanceTo(eyeA)).FirstOrDefault();
                if (tA == null) { Log("anims " + p[1] + ": none within 96"); break; }
                var anims = tA.AnimManager?.Animator?.Animations;
                string list = anims == null ? "no animator" : string.Join(" ", anims.Where(a => a != null && (a.Active || a.Running))
                    .Select(a => (a.Animation?.Code ?? "?") + "(" + a.EasingFactor.ToString("0.0#", CultureInfo.InvariantCulture) + ")"));
                Log("anims " + p[1] + ": " + (list.Length == 0 ? "none running" : list) + "   [" + tA.Code + ", " + string.Format(CultureInfo.InvariantCulture, "{0:0.0}", tA.Pos.XYZ.DistanceTo(eyeA)) + " blocks, at "
                    + string.Format(CultureInfo.InvariantCulture, "{0:0.00} {1:0.00} {2:0.00}", tA.Pos.X, tA.Pos.Y, tA.Pos.Z) + "]");
                break;
            }
            case "hbaudit": { var a = new Audit(capi, dir, Log); a.Handbook(p.Length > 2 ? (int)D(p[1]) : 1, p.Length > 2 ? (int)D(p[2]) : 1); WaitFor("the audit", () => a.Done, 85000); break; }
            case "recipeaudit": { var a = new Audit(capi, dir, Log); a.Recipes(); WaitFor("the audit", () => a.Done, 85000); break; }
            case "animwatch":
            {
                // animwatch text seconds: for that long, a log line each time the set of active animations of the nearest entity
                // whose code contains text changes, with its controls (what stops an animation, and when)
                var tW = capi.World.GetEntitiesAround(e.Pos.XYZ, 96, 96, x => x is not EntityPlayer && x.Code != null && x.Code.Path.Contains(p[1]))
                    .OrderBy(x => x.Pos.XYZ.DistanceTo(e.Pos.XYZ)).FirstOrDefault();
                if (tW == null) { Log("animwatch " + p[1] + ": none within 96"); break; }
                double secs = p.Length > 2 ? D(p[2]) : 10;
                var w0 = DateTime.UtcNow; string last = null; long wid = 0;
                wid = capi.Event.RegisterGameTickListener(_ =>
                {
                    double t = (DateTime.UtcNow - w0).TotalSeconds;
                    var an = tW.AnimManager;
                    string now = "active [" + string.Join(" ", an.ActiveAnimationsByAnimCode.Select(k => k.Key + (k.Value.WasStartedFromTrigger ? "*" : "") + "/" + k.Value.AnimationSpeed.ToString("0.##", CultureInfo.InvariantCulture)))
                        + "] running [" + string.Join(" ", (an.Animator?.Animations ?? Array.Empty<RunningAnimation>()).Where(a => a != null && (a.Active || a.Running)).Select(a => a.Animation?.Code + (a.Active ? "" : "-") + "x" + a.Iterations))
                        + "] " + ((tW as EntityAgent)?.CurrentControls.ToString() ?? "-") + " ground " + tW.OnGround + " swim " + tW.Swimming + " rendered " + tW.IsRendered + " state " + tW.State + " animator " + (an.Animator?.GetHashCode() ?? 0);
                    if (now != last) { Log(string.Format(CultureInfo.InvariantCulture, "animwatch {0:0.00} {1} {2}", t, tW.Code, now)); last = now; }
                    if (t > secs) capi.Event.UnregisterGameTickListener(wid);
                }, 10);
                break;
            }
            case "wait":
                Wait((int)D(p[1]));
                break;
            case "waitchat":
            {
                int seen = chatAtCmd;
                WaitFor("chat", () => chatLines > seen, p.Length > 1 ? (int)D(p[1]) : 30000, () => Wait(500));
                break;
            }
            case "fps":
            {
                fpsFrames = new System.Collections.Generic.List<double>();
                fpsStart = DateTime.UtcNow;
                fpsLabel = p.Length > 2 ? p[2] : "-";
                int secs = (int)D(p[1]);
                fpsUntil = fpsStart.AddSeconds(secs);
                // ("bg": the commands after it run during the sampling, e.g. a walk or a string of teleports)
                if (!(p.Length > 3 && p[3] == "bg")) WaitFor("fps", () => fpsFrames == null, secs * 1000 + 10000);
                break;
            }
            case "mark":
            {
                double heading = Heading(e);
                string m = string.Format(CultureInfo.InvariantCulture, "{0} {1:0.00} {2:0.00} {3:0.00} {4:0.0} {5:0.0} {6:HH:mm:ss.fff} {7}", p.Length > 1 ? p[1] : "-",
                    e.Pos.X, e.Pos.Y, e.Pos.Z, heading, 180 - e.Pos.Pitch * 180 / Math.PI, DateTime.Now, DateTimeOffset.UtcNow.ToUnixTimeMilliseconds());
                try { File.AppendAllText(Path.Combine(dir, "marks.txt"), m + "\n"); File.AppendAllText(Path.Combine(dir, "chat.txt"), "#mark " + m + "\n"); } catch { }
                Log("mark " + m);
                break;
            }
            case "shot":
            case "mega":
            {
                // every client on the machine saves its screenshots to the one GamePaths.Screenshots folder, and a shot is the
                // newest file there: with two rig lanes the other lane's frame was taken as this one's (mammals runs 4885 and
                // 10077: plates of a forest). The folder is held under a lock file from the key press until the file is moved
                string name = p[1], key = p[0] == "mega" ? "megascreenshot" : "screenshot";
                var lockFrom = DateTime.UtcNow;
                WaitFor("screenshot folder", () => TryShotLock() || (DateTime.UtcNow - lockFrom).TotalSeconds > 20, 30000, () =>
                {
                    if (shotLock == null) Log("  screenshot folder still locked after 20 s: shooting anyway");
                    capi.Input.GetHotKeyByCode(key)?.Handler?.Invoke(new KeyCombination());
                    try { Log("light " + name + " " + LightLine()); } catch (Exception ex) { Log("light " + name + " failed: " + ex.Message); }
                    pendingShot = name; pendingKey = key; shotTries = 0; shotFailed = false;
                    shotAt = DateTime.UtcNow;
                    Log(string.Format(CultureInfo.InvariantCulture, "  at {0:0.0} {1:0.0} {2:0.0} heading {3:0} pitch {4:0}", e.Pos.X, e.Pos.Y, e.Pos.Z,
                        Heading(e), 180 - e.Pos.Pitch * 180 / Math.PI));
                });
                break;
            }
            default:
                Log("unknown command " + p[0]);
                break;
        }
    }
}
