# Washington DNR lidar: hand downloads for the detail gaps

Written 2026-12-15. The Washington DNR Lidar Portal's robots.txt (`Disallow: /download`, `/query`, `/arcgis/`) asks every automated client to stay off its download and query endpoints, which is why scripted downloads got 403 on 2026-12-08. So these are downloaded by hand in a browser.

Each link is the portal's own "custom download" for one landmark box from `tools/baker/detail-landmarks-washington.json`, for every DTM dataset whose bounding box meets it (`ids=`). The portal zips only the tiles that meet the box; a dataset that turns out not to cover it adds nothing. Datasets are listed newest first; the baker uses the newest one that covers a tile.

Save each zip, unopened, to `D:\RealWorld\baker-cache\lidar\wa-dnr\<folder>\`.

Licence: Washington Geological Survey terms (free to use and modify, commercially or not, when cited); see `tools/baker/detail-states.json`.

## Mount Rainier summit, crater, glacier heads and Little Tahoma

- Folder: `rainier`
- Box (S, W to N, E): 46.7937, -121.8496 to 46.9107, -121.6654
- Datasets: Rainier Wali 2022 (1693), Rainier 2007 (810), Pierce County 2026 (1903)
- [Download](https://lidarportal.dnr.wa.gov/download?geojson=%7B%22type%22%3A%22Polygon%22%2C%22coordinates%22%3A%5B%5B%5B-121.8496%2C46.7937%5D%2C%5B-121.6654%2C46.7937%5D%2C%5B-121.6654%2C46.9107%5D%2C%5B-121.8496%2C46.9107%5D%2C%5B-121.8496%2C46.7937%5D%5D%5D%7D&ids=1693%2C810%2C1903)

## Mount Olympus and the Blue Glacier

- Folder: `olympus`
- Box (S, W to N, E): 47.772, -123.7509 to 47.826, -123.6571
- Datasets: Olympics Wali 2022 (1687), Olympics South Opsw 2019 (1373), Olympics North Opsw 2018 (1361), Olympics 2017 (1162), Olympic Park 2014 (1391)
- [Download](https://lidarportal.dnr.wa.gov/download?geojson=%7B%22type%22%3A%22Polygon%22%2C%22coordinates%22%3A%5B%5B%5B-123.7509%2C47.772%5D%2C%5B-123.6571%2C47.772%5D%2C%5B-123.6571%2C47.826%5D%2C%5B-123.7509%2C47.826%5D%2C%5B-123.7509%2C47.772%5D%5D%5D%7D&ids=1687%2C1373%2C1361%2C1162%2C1391)

## Mount Anderson

- Folder: `anderson`
- Box (S, W to N, E): 47.7032, -123.3583 to 47.7392, -123.3049
- Datasets: Olympics Wali 2022 (1687), Olympics South Opsw 2019 (1373), Olympics North Opsw 2018 (1361), Olympics 2017 (1162), Olympic Park 2014 (1391)
- [Download](https://lidarportal.dnr.wa.gov/download?geojson=%7B%22type%22%3A%22Polygon%22%2C%22coordinates%22%3A%5B%5B%5B-123.3583%2C47.7032%5D%2C%5B-123.3049%2C47.7032%5D%2C%5B-123.3049%2C47.7392%5D%2C%5B-123.3583%2C47.7392%5D%2C%5B-123.3583%2C47.7032%5D%5D%5D%7D&ids=1687%2C1373%2C1361%2C1162%2C1391)

## Mount Deception and Mount Mystery

- Folder: `deception`
- Box (S, W to N, E): 47.7836, -123.2542 to 47.825, -123.2006
- Datasets: Olympics Wali 2022 (1687), Olympics South Opsw 2019 (1373), Olympics North Opsw 2018 (1361), Olympics 2017 (1162), Olympic Park 2014 (1391)
- [Download](https://lidarportal.dnr.wa.gov/download?geojson=%7B%22type%22%3A%22Polygon%22%2C%22coordinates%22%3A%5B%5B%5B-123.2542%2C47.7836%5D%2C%5B-123.2006%2C47.7836%5D%2C%5B-123.2006%2C47.825%5D%2C%5B-123.2542%2C47.825%5D%2C%5B-123.2542%2C47.7836%5D%5D%5D%7D&ids=1687%2C1373%2C1361%2C1162%2C1391)

## Mount Constance

- Folder: `constance`
- Box (S, W to N, E): 47.7565, -123.1514 to 47.7889, -123.1032
- Datasets: Olympics Wali 2022 (1687), Olympics South Opsw 2019 (1373), Olympics North Opsw 2018 (1361), Olympics 2017 (1162), Olympic Park 2014 (1391)
- [Download](https://lidarportal.dnr.wa.gov/download?geojson=%7B%22type%22%3A%22Polygon%22%2C%22coordinates%22%3A%5B%5B%5B-123.1514%2C47.7565%5D%2C%5B-123.1032%2C47.7565%5D%2C%5B-123.1032%2C47.7889%5D%2C%5B-123.1514%2C47.7889%5D%2C%5B-123.1514%2C47.7565%5D%5D%5D%7D&ids=1687%2C1373%2C1361%2C1162%2C1391)

## Cape Flattery and Tatoosh Island

- Folder: `flattery`
- Box (S, W to N, E): 48.365, -124.745 to 48.402, -124.7
- Datasets: Wa Coast Elnino 2016 (1300), Coast Usace 2010 (751)
- [Download](https://lidarportal.dnr.wa.gov/download?geojson=%7B%22type%22%3A%22Polygon%22%2C%22coordinates%22%3A%5B%5B%5B-124.745%2C48.365%5D%2C%5B-124.7%2C48.365%5D%2C%5B-124.7%2C48.402%5D%2C%5B-124.745%2C48.402%5D%2C%5B-124.745%2C48.365%5D%5D%5D%7D&ids=1300%2C751)

## Mount Adams summit and glaciers

- Folder: `adams`
- Box (S, W to N, E): 46.1484, -121.569 to 46.2564, -121.413
- Datasets: East Cascades South 2020 (1615), Lewis East Sthelens 2020 (1525)
- [Download](https://lidarportal.dnr.wa.gov/download?geojson=%7B%22type%22%3A%22Polygon%22%2C%22coordinates%22%3A%5B%5B%5B-121.569%2C46.1484%5D%2C%5B-121.413%2C46.1484%5D%2C%5B-121.413%2C46.2564%5D%2C%5B-121.569%2C46.2564%5D%2C%5B-121.569%2C46.1484%5D%5D%5D%7D&ids=1615%2C1525)
