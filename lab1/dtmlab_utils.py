"""Small helpers shared by the CIVE 5397/7397 lab notebooks.

Open this file and read it: nothing here is hidden machinery. It finds the lab data, checks it,
prints the check-cell messages, and holds the few calculations that are not the point of a lab
(averaging a 1 m grid into 30 m cells, sampling a geoid grid, drawing a hillshade).
"""
import hashlib
import importlib
import pathlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent


# ---------------------------------------------------------------- data and setup

def data_dir():
    """The folder that holds the lab's data files."""
    return HERE / 'data'


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def check_setup(packages):
    """CHECK A: every package imports and every data file matches its checksum."""
    failed = []
    for name in packages:
        try:
            module = importlib.import_module(name)
            print(f'  {name:12s} {getattr(module, "__version__", "")}')
        except Exception:
            failed.append(name)
    sums = data_dir() / 'SHA256SUMS'
    bad = []
    if not sums.exists():
        bad.append('SHA256SUMS')
    else:
        for line in sums.read_text().splitlines():
            digest, name = line.split(maxsplit=1)
            path = data_dir() / name
            if not path.exists() or sha256(path) != digest:
                bad.append(name)
    if failed:
        check('A', False, 'these packages did not import: ' + ', '.join(failed)
              + '. Run the setup cell again; if it still fails, bring this message to class.')
    elif bad:
        check('A', False, 'these data files are missing or damaged: ' + ', '.join(bad)
              + '. Delete the data folder and run the setup cell again.')
    else:
        check('A', True)


def check(name, ok, hint=''):
    """Print the result of a check cell. A check says whether, never what the answer is."""
    if ok:
        print(f'CHECK {name}: PASS')
    else:
        print(f'CHECK {name}: look again. {hint}')
    return ok


# ---------------------------------------------------------------- rasters

def hillshade(z, dx, dy, azimuth=315.0, altitude=45.0):
    """Hillshade of a grid z with cell sizes dx, dy in meters (light from the northwest by default)."""
    gy, gx = np.gradient(z, dy, dx)
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    az, alt = np.radians(azimuth), np.radians(altitude)
    return np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)


def cell_size_m(res_deg, lat_deg):
    """North-south and east-west size, in meters, of a cell res_deg degrees wide at latitude lat_deg."""
    ns = res_deg * 111132.954
    ew = res_deg * 111319.491 * np.cos(np.radians(lat_deg))
    return ns, ew


def profile(src, lon, lat_start, lat_end, n=200):
    """Heights of a geographic raster along a north-south line at longitude lon."""
    from rasterio.transform import rowcol
    lats = np.linspace(lat_start, lat_end, n)
    rows, cols = rowcol(src.transform, [lon] * n, lats)
    z = src.read(1)
    return lats, z[np.array(rows), np.array(cols)].astype(float)


def mean_in_cells(fine_path, coarse_path):
    """Average a projected 1 m grid into the cells of a geographic grid, without resampling.

    Each 1 m cell centre is converted to longitude and latitude and dropped into the coarse cell
    that contains it. Returns the mean, the standard deviation and the count per coarse cell.
    """
    import rasterio
    from pyproj import Transformer
    with rasterio.open(fine_path) as f:
        z = f.read(1).astype(float)
        z[z == f.nodata] = np.nan
        t, crs = f.transform, f.crs
    with rasterio.open(coarse_path) as c:
        ct, ny, nx = c.transform, c.height, c.width
    rows, cols = np.mgrid[0:z.shape[0], 0:z.shape[1]]
    x = t.c + t.a * (cols + 0.5)
    y = t.f + t.e * (rows + 0.5)
    lon, lat = Transformer.from_crs(crs, 'EPSG:4326', always_xy=True).transform(x.ravel(), y.ravel())
    ix = np.floor((lon - ct.c) / ct.a).astype(int)
    iy = np.floor((lat - ct.f) / ct.e).astype(int)
    ok = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny) & np.isfinite(z.ravel())
    k = iy[ok] * nx + ix[ok]
    v = z.ravel()[ok]
    n = np.bincount(k, minlength=nx * ny)
    s = np.bincount(k, v, minlength=nx * ny)
    s2 = np.bincount(k, v * v, minlength=nx * ny)
    with np.errstate(invalid='ignore', divide='ignore'):
        mean = np.where(n > 0, s / n, np.nan)
        sd = np.sqrt(np.maximum(np.where(n > 0, s2 / n - mean ** 2, np.nan), 0))
    return mean.reshape(ny, nx), sd.reshape(ny, nx), n.reshape(ny, nx)


def fraction_in_cells(class_path, coarse_path, classes):
    """Fraction of the 10 m land-cover cells inside each coarse cell that belong to the given classes."""
    import rasterio
    with rasterio.open(class_path) as w:
        wc, wt = w.read(1), w.transform
    with rasterio.open(coarse_path) as c:
        ct, ny, nx = c.transform, c.height, c.width
    rows, cols = np.mgrid[0:wc.shape[0], 0:wc.shape[1]]
    ix = np.floor((wt.c + wt.a * (cols + 0.5) - ct.c) / ct.a).astype(int).ravel()
    iy = np.floor((wt.f + wt.e * (rows + 0.5) - ct.f) / ct.e).astype(int).ravel()
    ok = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny)
    k = iy[ok] * nx + ix[ok]
    hit = np.isin(wc.ravel()[ok], classes).astype(float)
    total = np.bincount(k, minlength=nx * ny)
    return (np.bincount(k, hit, minlength=nx * ny) / np.maximum(total, 1)).reshape(ny, nx)


# ---------------------------------------------------------------- heights and frames

def geoid_height(grids, name, lon, lat):
    """Geoid undulation N (m) from a cropped grid, by bilinear interpolation.

    grids is the lab's geoid file (numpy npz); name is 'egm2008', 'geoid12b' or 'geoid18'.
    """
    from scipy.interpolate import RegularGridInterpolator
    la, lo, z = grids[name + '_lat'], grids[name + '_lon'], grids[name]
    if la[0] > la[-1]:
        la, z = la[::-1], z[::-1]
    pts = np.column_stack([np.ravel(lat), np.ravel(lon)])
    return RegularGridInterpolator((la, lo), z)(pts).reshape(np.shape(lon))


def itrf2014_to_nad83(lon, lat, h, epoch=2013.0):
    """Ellipsoidal heights from ITRF2014 to NAD 83(2011), with PROJ's 14-parameter transformation.

    Returns lon, lat and h in NAD 83(2011). epoch is the decimal year of the observation.
    """
    from pyproj import Transformer
    t = Transformer.from_crs('EPSG:7912', 'EPSG:6319')
    shape = np.shape(h)
    la, lo, hh, _ = t.transform(np.ravel(lat), np.ravel(lon), np.ravel(h), np.full(np.size(h), epoch))
    return np.reshape(lo, shape), np.reshape(la, shape), np.reshape(hh, shape)


def nad83_to_itrf2014(lon, lat, h, epoch=2013.0):
    """Ellipsoidal heights from NAD 83(2011) to ITRF2014: the reverse of itrf2014_to_nad83."""
    from pyproj import Transformer
    t = Transformer.from_crs('EPSG:6319', 'EPSG:7912')
    shape = np.shape(h)
    la, lo, hh, _ = t.transform(np.ravel(lat), np.ravel(lon), np.ravel(h), np.full(np.size(h), epoch))
    return np.reshape(lo, shape), np.reshape(la, shape), np.reshape(hh, shape)
