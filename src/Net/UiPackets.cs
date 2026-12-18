using ProtoBuf;

namespace RealWorld.Net
{
    // The coordinate box's and cheat menu's messages on the "realworld-ui" channel (RealWorldUi). All small: the world's
    // mapping once on join, a status line about once a second while the box is shown, and the menu's button presses.

    /// <summary>Server to client, on join: this is a Real World world, and how it maps to latitude and longitude.</summary>
    [ProtoContract(ImplicitFields = ImplicitFields.AllPublic)]
    public class UiWorldInfo
    {
        public double CenterLat, CenterLon, RadiusKm;
        public int MapSizeX, MapSizeZ, SeaLevel;
        /// <summary>For each place in places.json (in its order): whether it lies in the baked area of this world.</summary>
        public bool[] PlaceAvailable;
        /// <summary>A stable hash of the place names in the order of <see cref="PlaceAvailable"/> (<see cref="RealWorld.Data.Places.ListHash"/>):
        /// a client whose own list differs (another version, another mod's places file) cannot match the flags by index. 0 when not sent.</summary>
        [ProtoMember(100)]
        public long PlacesHash;
        /// <summary>The tree roster's species ids, for each its size classes joined with commas, and the domain its roster
        /// entry came from (whose lang names it: &lt;domain&gt;:treegen-species-&lt;id&gt;).</summary>
        public string[] Species, SpeciesSizes, SpeciesDomains;
        public bool Roads, Ruins;
        /// <summary>The add-on mods' cheat menu buttons (RealWorldUi.AddMenuButton), the same length each: id, heading,
        /// label and hover text, the last three lang keys with their domain ("" for no hover).</summary>
        public string[] ButtonIds, ButtonSections, ButtonLabels, ButtonHovers;
    }

    /// <summary>Client to server: what is where I stand (the server answers with <see cref="UiStatus"/>).</summary>
    [ProtoContract(ImplicitFields = ImplicitFields.AllPublic)]
    public class UiStatusRequest
    {
        public int Seq;
    }

    /// <summary>Server to client: the real elevation, the nearest named place and the vegetation class at the player.</summary>
    [ProtoContract(ImplicitFields = ImplicitFields.AllPublic)]
    public class UiStatus
    {
        public int Seq;
        public double ElevationM;
        public bool InData;
        public string Place, PlaceDirection;
        public double PlaceKm;
        public string Vegetation;
        /// <summary>The player may grow trees (/rwtree needs server admin rights): the Trees tab hides Grow when not. Sent with
        /// every status, so a promotion after joining shows.</summary>
        public bool CanGrow;
    }

    /// <summary>Client to server: a cheat menu button. The server checks the player may use it and what it asks for.</summary>
    [ProtoContract(ImplicitFields = ImplicitFields.AllPublic)]
    public class UiAction
    {
        public string Action;
        public string Arg, Arg2;
        public double A, B;
    }

    /// <summary>Server to client: the World info tab's text, or an order to open the menu or toggle the box.</summary>
    [ProtoContract(ImplicitFields = ImplicitFields.AllPublic)]
    public class UiReply
    {
        /// <summary>"info" (Text is the World info tab's text), "openmenu", "togglehud", "denied" (Text says why).</summary>
        public string Kind;
        public string Text;
    }
}
