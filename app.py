#app.py 25101198 체 아담 하리스 빈 체 모하마드 슈크리

import io
import math
from pathlib import Path
import tempfile

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from contourgenerator import ContourGenerator
from parser import DigitalElevationModelParser
from watershedanalyzer import WatershedAnalyzer

st.set_page_config(
    page_title="Isoline Topography & Watershed Visualizer",
    layout="wide",
)

st.title("Isoline Topography & Watershed Visualizer")
st.caption(
    "Explore terrain elevation contours and downhill water flow paths from 2D elevation grids, "
    "point tables (CSV/TXT), or GeoTIFF elevation maps."
)

BAD_VALUES = {-9999.0, -9999, -32768.0, -32768}

FILE_LAYOUTS = {
    "2D Elevation Grid (Rows × Columns Table)": "matrix",
    "Scattered Point Table (X, Y, Elevation Columns)": "tabular",
}

GRID_METHODS = {
    "Smooth Distance Blending (IDW — best for sparse points)": "idw",
    "Grid Cell Average (Binned — best for dense points)": "binned",
}

TERRAIN_PALETTES = {
    "Terrain (Lowland Green to Mountain Brown/White)": "terrain",
    "Viridis (Perceptual Blue-Green-Yellow)": "viridis",
    "Cividis (Colorblind-Safe Navy-Olive-Yellow)": "cividis",
    "Magma (Dark Purple-Red-Warm Cream)": "magma",
}

WATER_PALETTES = {
    "Classic Water Blue (Light to Deep Blue)": "Blues",
    "Purple-to-Blue (Soft Lilac to Deep Blue)": "PuBu",
    "Green-to-Blue (Aqua-Green to Deep Blue)": "GnBu",
    "Yellow-Green-Blue (Pale Lime to Deep Blue)": "YlGnBu",
}


def figure_to_png(figure, dpi=200):
    memory_file = io.BytesIO()
    figure.savefig(memory_file, format="png", dpi=dpi, bbox_inches="tight")
    memory_file.seek(0)
    return memory_file.getvalue()

def fix_elevation_values(raw_values, nodata_value=None):
    heights = np.asarray(raw_values, dtype=float)
    if heights.ndim != 2:
        raise ValueError(f"Expected a 2D elevation array, got shape {heights.shape}.")

    bad_cells = ~np.isfinite(heights)
    for bad in BAD_VALUES:
        bad_cells |= np.isclose(heights, bad)
    if nodata_value is not None and np.isfinite(nodata_value):
        bad_cells |= np.isclose(heights, float(nodata_value))

    if np.all(bad_cells):
        raise ValueError("Elevation raster contains only NoData / invalid values.")

    if np.any(bad_cells):
        good_cells = heights[~bad_cells]
        replacement = float(np.nanmedian(good_cells))
        heights = np.where(bad_cells, replacement, heights)

    return heights

def read_tiff_elevation(tiff_bytes):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".tif") as temp_file:
        temp_file.write(tiff_bytes)
        tiff_path = temp_file.name

    try:
        try:
            import rasterio

            with rasterio.open(tiff_path) as raster:
                band_one = raster.read(1).astype(float)
                return fix_elevation_values(band_one, nodata_value=raster.nodata), raster.transform, raster.crs
        except ImportError:
            pass

        try:
            import tifffile

            image_data = tifffile.imread(tiff_path)
            if image_data.ndim == 3:
                image_data = image_data[0]
                return fix_elevation_values(np.asarray(image_data, dtype=float)), None, None
        except ImportError as err:
            raise ImportError(
                "GeoTIFF support requires `rasterio` (recommended) or `tifffile`. "
                "Install with: pip install rasterio"
            ) from err
    finally:
        Path(tiff_path).unlink(missing_ok=True)

def points_to_elevation_grid(
    table,
    x_name,
    y_name,
    z_name,
    nx=25,
    ny=25,
    method="idw",
    power=2.0,
):
    points = table[[x_name, y_name, z_name]].copy()
    for name in (x_name, y_name, z_name):
        points[name] = pd.to_numeric(points[name], errors="coerce")

    points = points.dropna()
    points = points[~points[z_name].isin(BAD_VALUES)]

    if points.empty:
        raise ValueError("No valid numeric elevation rows remained after cleaning.")

    xs = points[x_name].to_numpy(dtype=float)
    ys = points[y_name].to_numpy(dtype=float)
    zs = points[z_name].to_numpy(dtype=float)

    if np.ptp(xs) == 0 or np.ptp(ys) == 0:
        raise ValueError("Selected X or Y coordinates have zero spatial spread.")

    if method == "binned":
        x_bins = np.linspace(xs.min(), xs.max(), nx + 1)
        y_bins = np.linspace(ys.min(), ys.max(), ny + 1)
        col_idx = np.clip(np.digitize(xs, x_bins) - 1, 0, nx - 1)
        row_idx = np.clip(np.digitize(ys, y_bins) - 1, 0, ny - 1)

        total_height = np.zeros((ny, nx), dtype=float)
        point_count = np.zeros((ny, nx), dtype=float)
        np.add.at(total_height, (row_idx, col_idx), zs)
        np.add.at(point_count, (row_idx, col_idx), 1.0)

        binned_grid = np.full((ny, nx), np.nan, dtype=float)
        filled_cells = point_count > 0
        binned_grid[filled_cells] = total_height[filled_cells] / point_count[filled_cells]

        if np.any(np.isnan(binned_grid)):
            known_rows, known_cols = np.where(filled_cells)
            known_heights = binned_grid[known_rows, known_cols]
            empty_rows, empty_cols = np.where(np.isnan(binned_grid))
            row_gap = empty_rows[:, None] - known_rows[None, :]
            col_gap = empty_cols[:, None] - known_cols[None, :]
            closest = np.argmin(col_gap * col_gap + row_gap * row_gap, axis=1)
            binned_grid[empty_rows, empty_cols] = known_heights[closest]

        return np.asarray(binned_grid, dtype=float)

    x_line = np.linspace(xs.min(), xs.max(), nx)
    y_line = np.linspace(ys.min(), ys.max(), ny)
    mesh_x, mesh_y = np.meshgrid(x_line, y_line)

    x_diff = mesh_x.ravel()[:, None] - xs[None, :]
    y_diff = mesh_y.ravel()[:, None] - ys[None, :]
    squared_dist = x_diff * x_diff + y_diff * y_diff

    on_point = squared_dist == 0.0
    result = np.empty(x_diff.shape[0], dtype=float)
    touches_point = np.any(on_point, axis=1)

    if np.any(touches_point):
        result[touches_point] = zs[np.argmax(on_point[touches_point], axis=1)]

    if not np.all(touches_point):
        others = ~touches_point
        inverse_weights = 1.0 / (squared_dist[others] ** (power / 2.0))
        result[others] = (inverse_weights @ zs) / np.sum(inverse_weights, axis=1)

    return result.reshape((ny, nx))

def zoom_for_span(span_degrees):
    if span_degrees <= 0:
        return 15
    zoom_guess = math.log2(1125.0 / span_degrees)
    return int(np.clip(math.floor(zoom_guess), 3, 18))

def build_map_info(lons, lats):
    lons = np.asarray(lons, dtype=float)
    lats = np.asarray(lats, dtype=float)
    if lons.size == 0 or not (np.all(np.isfinite(lons)) and np.all(np.isfinite(lats))):
        return None
    if lats.min() < -90 or lats.max() > 90 or lons.min() < -180 or lons.max() > 180:
        return None

    center_lat = float((lats.min() + lats.max()) / 2.0)
    center_lon = float((lons.min() + lons.max()) / 2.0)
    span = float(max(lons.max() - lons.min(), lats.max() - lats.min()))
    zoom = zoom_for_span(span)
    link = (
        "https://www.google.com/maps/@?api=1&map_action=map"
        f"&center={center_lat:.6f},{center_lon:.6f}&zoom={zoom}&basemap=terrain"
    )
    return {"lat": center_lat, "lon": center_lon, "zoom": zoom, "link": link}

def raster_map_info(transform, crs, row_from, row_to, col_from, col_to):
    if transform is None or crs is None:
        return None
    try:
        from rasterio.warp import transform as warp_points
    except ImportError:
        return None

    try:
        corner_cols = [col_from, col_to, col_from, col_to]
        corner_rows = [row_from, row_from, row_to, row_to]
        corner_xs = []
        corner_ys = []
        for corner_col, corner_row in zip(corner_cols, corner_rows):
            map_x, map_y = transform * (corner_col, corner_row)
            corner_xs.append(map_x)
            corner_ys.append(map_y)
        lons, lats = warp_points(crs, "EPSG:4326", corner_xs, corner_ys)
        return build_map_info(lons, lats)
    except Exception:
        return None

def point_table_map_info(table, x_name, y_name, z_name, lat_name, lon_name):
    if lat_name is None or lon_name is None:
        return None

    used_names = list(dict.fromkeys([x_name, y_name, z_name, lat_name, lon_name]))
    used = table[used_names].copy()
    for name in used_names:
        used[name] = pd.to_numeric(used[name], errors="coerce")

    used = used.dropna()
    used = used[~used[z_name].isin(BAD_VALUES)]
    if used.empty:
        return None

    return build_map_info(used[lon_name].to_numpy(), used[lat_name].to_numpy())

def find_column_index(column_names, wanted_names, backup_index=0):
    for wanted in wanted_names:
        if wanted in column_names:
            return column_names.index(wanted)
    return min(backup_index, max(len(column_names) - 1, 0))

def copy_value(from_key, to_key):
    st.session_state[to_key] = st.session_state[from_key]

def linked_input(
    title,
    low,
    high,
    start_value,
    prefix,
    step=1,
    note=None,
):
    box_key = f"{prefix}_num"
    bar_key = f"{prefix}_sld"

    safe_start = int(np.clip(start_value, low, high))
    if box_key not in st.session_state:
        st.session_state[box_key] = safe_start
    if bar_key not in st.session_state:
        st.session_state[bar_key] = safe_start

    st.session_state[box_key] = int(np.clip(st.session_state[box_key], low, high))
    st.session_state[bar_key] = int(np.clip(st.session_state[bar_key], low, high))

    st.caption(f"**{title}** (`{low}` – `{high}`)")
    if note:
        st.caption(note)

    left_col, right_col = st.columns([2, 3])
    with left_col:
        st.number_input(
            f"{title} exact",
            min_value=low,
            max_value=high,
            step=step,
            key=box_key,
            label_visibility="collapsed",
            on_change=copy_value,
            args=(box_key, bar_key),
        )
    with right_col:
        st.slider(
            f"{title} slider",
            min_value=low,
            max_value=high,
            step=step,
            key=bar_key,
            label_visibility="collapsed",
            on_change=copy_value,
            args=(bar_key, box_key),
        )

    return int(st.session_state[box_key])

def parse_lat_lon(text):
    pieces = text.replace(",", " ").split()
    if len(pieces) != 2:
        return None
    try:
        lat_value = float(pieces[0])
        lon_value = float(pieces[1])
    except ValueError:
        return None
    if not (-90 <= lat_value <= 90 and -180 <= lon_value <= 180):
        return None
    return lat_value, lon_value

def location_to_pixel(transform, crs, lat, lon):
    if transform is None or crs is None:
        return None
    try:
        from rasterio.warp import transform as warp_points

        xs, ys = warp_points("EPSG:4326", crs, [lon], [lat])
        col_pos, row_pos = ~transform * (xs[0], ys[0])
        return float(row_pos), float(col_pos)
    except Exception:
        return None

def aster_tile_name(lat, lon):
    lat_floor = math.floor(lat)
    lon_floor = math.floor(lon)
    lat_part = f"{'N' if lat_floor >= 0 else 'S'}{abs(lat_floor):02d}"
    lon_part = f"{'E' if lon_floor >= 0 else 'W'}{abs(lon_floor):03d}"
    return lat_part + lon_part

def crop_window_for_pixel(row_pos, col_pos, window, total_rows, total_cols):
    window_rows = int(min(window, total_rows))
    window_cols = int(min(window, total_cols))
    row_start = int(round(row_pos)) - window_rows // 2
    col_start = int(round(col_pos)) - window_cols // 2
    row_start = max(0, min(row_start, total_rows - window_rows))
    col_start = max(0, min(col_start, total_cols - window_cols))
    return row_start, row_start + window_rows, col_start, col_start + window_cols

def jump_to_location(transform, crs, total_rows, total_cols, file_name):
    parsed = parse_lat_lon(st.session_state.get("jump_coords", ""))
    if parsed is None:
        st.session_state["jump_message"] = (
            file_name,
            "error",
            "Type the location as `latitude, longitude`, for example `37.5665, 126.9780`.",
        )
        return

    lat_value, lon_value = parsed
    pixel = location_to_pixel(transform, crs, lat_value, lon_value)
    if pixel is None:
        st.session_state["jump_message"] = (
            file_name,
            "error",
            "This file has no usable location information, so it cannot be searched by coordinates.",
        )
        return

    row_pos, col_pos = pixel
    if not (0 <= row_pos < total_rows and 0 <= col_pos < total_cols):
        directions = []
        if row_pos < 0:
            directions.append("north")
        elif row_pos >= total_rows:
            directions.append("south")
        if col_pos < 0:
            directions.append("west")
        elif col_pos >= total_cols:
            directions.append("east")
        st.session_state["jump_message"] = (
            file_name,
            "error",
            f"That point is outside this file (it lies to the {' and '.join(directions)}). "
            f"If this is an ASTER GDEM tile, you need the tile named {aster_tile_name(lat_value, lon_value)}.",
        )
        return

    window = int(st.session_state.get("jump_size", 80))
    row_start, row_end, col_start, col_end = crop_window_for_pixel(row_pos, col_pos, window, total_rows, total_cols)
    for prefix, value in (
        ("gt_r_start", row_start),
        ("gt_r_end", row_end),
        ("gt_c_start", col_start),
        ("gt_c_end", col_end),
    ):
        st.session_state[f"{prefix}_num"] = value
        st.session_state[f"{prefix}_sld"] = value

    st.session_state["jump_message"] = (
        file_name,
        "success",
        f"Cropped to rows {row_start}–{row_end} and columns {col_start}–{col_end}, "
        f"centered on row {row_pos:.1f}, column {col_pos:.1f}.",
    )

with st.sidebar:
    st.header("1. Elevation Data")
    user_file = st.file_uploader(
        "Upload DEM CSV, TXT, or GeoTIFF",
        type=["csv", "txt", "tif", "tiff"],
        help="Upload a 2D elevation grid, a table with X/Y/Elevation columns, or a GeoTIFF (.tif/.tiff) file.",
    )

    extension = Path(user_file.name).suffix.lower() if user_file is not None else ""
    is_tiff = extension in {".tif", ".tiff"}

    layout_choice = "matrix"
    separator = ","
    point_settings = {}
    map_columns = {"lat_name": None, "lon_name": None}

    if not is_tiff:
        default_layout = 1 if extension == ".csv" else 0
        layout_label = st.radio(
            "How is your CSV/TXT organized?",
            list(FILE_LAYOUTS.keys()),
            index=default_layout,
            help="Choose 2D Grid if numbers are already laid out as rows and columns, or Point Table if there are separate X, Y, and Elevation columns.",
        )
        layout_choice = FILE_LAYOUTS[layout_label]

        if layout_choice == "matrix":
            separator = st.text_input(
                "Value separator (delimiter)",
                value=",",
                help="Character separating numbers in each row, such as ',' for CSV or ' ' / '\\t' for space/tab-separated text.",
            )
        elif user_file is not None:
            user_file.seek(0)
            table_preview = pd.read_csv(user_file)
            column_list = list(table_preview.columns)

            st.subheader("Point Table to Grid Settings")
            x_choice = st.selectbox(
                "Horizontal coordinate column (X)",
                column_list,
                index=find_column_index(column_list, ["CoordX", "longitude", "lon", "x"], 0),
            )
            y_choice = st.selectbox(
                "Vertical coordinate column (Y)",
                column_list,
                index=find_column_index(column_list, ["CoordY", "latitude", "lat", "y"], 1),
            )
            z_choice = st.selectbox(
                "Elevation / height column (Z)",
                column_list,
                index=find_column_index(
                    column_list,
                    [
                        "water_surface_elevation_NAVD88",
                        "water_surface_elevation_WGS84",
                        "elevation",
                        "z",
                    ],
                    min(2, len(column_list) - 1),
                ),
            )
            width_cells = st.slider(
                "Grid width (columns across X)",
                min_value=10,
                max_value=80,
                value=25,
                step=5,
                help="More columns give finer detail but take slightly longer to compute.",
            )
            height_cells = st.slider(
                "Grid height (rows across Y)",
                min_value=10,
                max_value=80,
                value=25,
                step=5,
                help="More rows give finer detail but take slightly longer to compute.",
            )
            method_label = st.selectbox(
                "How should points be turned into a grid?",
                list(GRID_METHODS.keys()),
                index=0,
                help="IDW blends nearby points smoothly; Binned averages points that fall inside each cell.",
            )
            chosen_method = GRID_METHODS[method_label]
            lat_options = ["(none)"] + column_list

            lat_choice = st.selectbox(
                "Latitude column (for the Google Maps link)",
                lat_options,
                index=find_column_index(lat_options, ["latitude", "lat"], 0),
                help="Optional. Pick (none) if your table has no latitude/longitude columns.",
            )
            lon_choice = st.selectbox(
                "Longitude column (for the Google Maps link)",
                lat_options,
                index=find_column_index(lat_options, ["longitude", "lon", "lng"], 0),
            )
            map_columns = {
                "lat_name": None if lat_choice == "(none)" else lat_choice,
                "lon_name": None if lon_choice == "(none)" else lon_choice,
            }
            point_settings = {
                "table": table_preview,
                "x_name": x_choice,
                "y_name": y_choice,
                "z_name": z_choice,
                "nx": width_cells,
                "ny": height_cells,
                "method": chosen_method,
            }

    st.header("2. Contour Map Style")
    fill_bands = st.checkbox(
        "Color-fill elevation bands",
        value=True,
        help="Shade regions between contour lines instead of showing contour lines alone.",
    )
    spacing_choice = st.radio(
        "Contour spacing",
        ["Automatic number of bands", "Fixed elevation step"],
        index=0,
        help="Automatic divides the elevation range evenly; Fixed step draws contours at exact height intervals.",
    )
    use_fixed_step = spacing_choice == "Fixed elevation step"
    step_size = st.number_input(
        "Elevation step between lines",
        min_value=0.05,
        value=10.0,
        step=0.5,
        help="Vertical elevation difference between adjacent contour lines when using a fixed step.",
    )
    band_count = st.slider(
        "Number of contour levels",
        min_value=4,
        max_value=20,
        value=8,
        help="Controls how many contour bands/lines are drawn automatically.",
    )
    terrain_label = st.selectbox(
        "Elevation color scheme",
        list(TERRAIN_PALETTES.keys()),
        index=0,
        help="Choose a color palette that fits your terrain or visual preference.",
    )
    terrain_palette = TERRAIN_PALETTES[terrain_label]

    st.header("3. Water Flow Map Style")
    lines_on_flow = st.checkbox(
        "Overlay elevation contour lines",
        value=True,
        help="Draw elevation lines over the flow map to see how water follows slopes.",
    )
    numbers_in_cells = st.checkbox(
        "Show flow count numbers in cells",
        value=False,
        help="Print contributing cell counts inside each grid square. Best on small grids (under 15×15) to avoid overlapping text.",
    )
    water_label = st.selectbox(
        "Flow accumulation color scheme",
        list(WATER_PALETTES.keys()),
        index=1,
        help="Lighter colors show minor flow; darker colors highlight major accumulation paths.",
    )
    water_palette = WATER_PALETTES[water_label]

    st.subheader("Drainage & Basin Extraction")
    show_streams = st.checkbox(
        "Highlight major drainage channels",
        value=True,
        help="Highlights high-accumulation cells where flow concentrates into streams or gullies.",
    )
    stream_quantile = st.slider(
        "Stream channel selectivity (top %)",
        min_value=50,
        max_value=99,
        value=90,
        step=1,
        help="Higher values show only the strongest main channels; lower values include smaller tributaries.",
    )
    show_pour_points = st.checkbox(
        "Mark outlet / pour points",
        value=True,
        help="Marks high-flow exit cells along the grid border or internal sinks.",
    )
    trace_basin = st.checkbox(
        "Trace upstream watershed for selected outlet",
        value=True,
        help="Finds all cells that drain uphill into the chosen outlet point.",
    )

loader = DigitalElevationModelParser("data/sample_dem.csv")
elevation = None
demo_mode = False
map_info = None

try:
    if user_file is not None and is_tiff:
        full_raster, tiff_transform, tiff_crs = read_tiff_elevation(user_file.getvalue())
        total_rows, total_cols = full_raster.shape

        with st.sidebar:
            st.subheader("GeoTIFF Crop & Stride")
            st.caption(f"Full raster size: `{total_rows} rows × {total_cols} cols`")
            st.subheader("Jump to a Location")
            st.text_input(
                "Latitude, longitude",
                key="jump_coords",
                placeholder="37.5665, 126.9780",
                help="Paste coordinates copied from Google Maps (right-click a spot, then click the numbers).",
            )
            st.number_input(
                "Window size (cells)",
                min_value=10,
                max_value=500,
                value=80,
                step=10,
                key="jump_size",
                help="How many cells wide and tall the crop should be around the location.",
            )
            st.button(
                "Center crop on this location",
                on_click=jump_to_location,
                args=(tiff_transform, tiff_crs, total_rows, total_cols, user_file.name),
            )
            jump_message = st.session_state.get("jump_message")
            if jump_message is not None and jump_message[0] == user_file.name:
                if jump_message[1] == "success":
                    st.success(jump_message[2])
                else:
                    st.warning(jump_message[2])
            
            row_from = linked_input(
                "Row Start (Top Crop)",
                0,
                max(total_rows - 1, 0),
                0,
                "gt_r_start",
                note="First row index to include.",
            )
            row_to = linked_input(
                "Row End (Bottom Crop)",
                min(row_from + 1, total_rows),
                total_rows,
                min(total_rows, row_from + 80),
                "gt_r_end",
                note="Last row index (exclusive) to include.",
            )
            col_from = linked_input(
                "Column Start (Left Crop)",
                0,
                max(total_cols - 1, 0),
                0,
                "gt_c_start",
                note="First column index to include.",
            )
            col_to = linked_input(
                "Column End (Right Crop)",
                min(col_from + 1, total_cols),
                total_cols,
                min(total_cols, col_from + 80),
                "gt_c_end",
                note="Last column index (exclusive) to include.",
            )
            skip = linked_input(
                "Stride (Skip Every Nth Pixel)",
                1,
                max(1, min(100, max(total_rows, total_cols))),
                1,
                "gt_stride",
                note="1 keeps every pixel; higher values sample every Nth row/column for faster rendering.",
            )

            new_height = len(range(row_from, row_to, skip))
            new_width = len(range(col_from, col_to, skip))
            st.info(f"Analyzed grid size: **`{new_height} × {new_width}`** cells")

        if row_to <= row_from or col_to <= col_from:
            st.error("Row and column end values must be greater than start values.")
            st.stop()

        elevation = full_raster[row_from:row_to:skip, col_from:col_to:skip]
        map_info = raster_map_info(tiff_transform, tiff_crs, row_from, row_to, col_from, col_to)
        loader.filePath = user_file.name
        loader.elevationGrid = elevation

    elif user_file is not None and layout_choice == "tabular" and point_settings:
        elevation = points_to_elevation_grid(**point_settings)
        map_info = point_table_map_info(
            point_settings["table"],
            point_settings["x_name"],
            point_settings["y_name"],
            point_settings["z_name"],
            map_columns["lat_name"],
            map_columns["lon_name"],
        )
        loader.filePath = user_file.name
        loader.elevationGrid = elevation

    elif user_file is not None:
        with tempfile.NamedTemporaryFile(delete=False, suffix=extension or ".csv") as temp_file:
            temp_file.write(user_file.getvalue())
            saved_path = temp_file.name
        loader = DigitalElevationModelParser(saved_path)
        elevation = loader.load_elevation_grid(fileDelimiter=separator)
        Path(saved_path).unlink(missing_ok=True)

    else:
        demo_mode = True
        demo_path = Path("data/sample_dem.csv")
        if demo_path.exists():
            loader = DigitalElevationModelParser(str(demo_path))
            elevation = loader.load_elevation_grid(fileDelimiter=separator)
        else:
            elevation = np.array(
                [
                    [100, 105, 120, 110],
                    [95, 150, 180, 115],
                    [90, 130, 140, 100],
                    [85, 88, 92, 95],
                ],
                dtype=float,
            )
            loader.elevationGrid = elevation
except Exception as error:
    st.error(f"Failed to prepare elevation grid: {error}")
    st.stop()

if elevation is None:
    st.error("Could not load elevation grid. Please check your file format, separator, or column selection.")
    st.stop()

if demo_mode:
    st.info("Showing built-in sample terrain. Upload a CSV, TXT, or GeoTIFF file in the sidebar to analyze your own data.")

summary = loader.calculate_terrain_statistics()
file_stem = Path(user_file.name).stem if user_file is not None else "sample_dem"

m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("Grid Size", f"{elevation.shape[0]} × {elevation.shape[1]}")
m2.metric("Lowest Elevation", f"{summary['minElevation']:.2f}")
m3.metric("Highest Elevation", f"{summary['maxElevation']:.2f}")
m4.metric("Average Elevation", f"{summary['meanElevation']:.2f}")
m5.metric("Local Peaks", int(summary["peakCount"]))

if map_info is not None:
    link_col, note_col = st.columns([1, 3])
    link_col.link_button("Open area in Google Maps", map_info["link"])
    note_col.caption(
        f"Map center: `{map_info['lat']:.5f}, {map_info['lon']:.5f}` (zoom {map_info['zoom']}). Opens in a new tab."
    )
elif user_file is not None:
    st.caption("A Google Maps link needs a GeoTIFF or a point table with latitude and longitude columns.")

contour_tab, flow_tab, table_tab = st.tabs(
    ["Elevation Contours", "Water Flow & Drainage", "Elevation & Flow Tables"]
)

with contour_tab:
    contour_maker = ContourGenerator(elevation)
    contour_figure = contour_maker.plot_isolines(
        levels=None if use_fixed_step else band_count,
        interval=step_size if use_fixed_step else None,
        cmap=terrain_palette,
        filled=fill_bands,
        title="2D Topographic Isolines",
        show=False,
    )
    st.pyplot(contour_figure)
    st.download_button(
        label="Download Contour Map (PNG)",
        data=figure_to_png(contour_figure),
        file_name=f"{file_stem}_contours.png",
        mime="image/png",
    )
    plt.close(contour_figure)

with flow_tab:
    water_tool = WatershedAnalyzer(elevation)
    direction_grid = water_tool.compute_flow_direction()
    accumulation_grid = water_tool.compute_flow_accumulation(direction_grid)

    stream_mask = (
        water_tool.extract_stream_network(
            accumulation_grid, quantile=stream_quantile / 100.0
        )
        if show_streams
        else None
    )
    pour_points = (
        water_tool.find_pour_points(accumulation_grid, direction_grid, top_n=5)
        if (show_pour_points or trace_basin)
        else []
    )

    selected_outlet = None
    watershed_mask = None
    if trace_basin and pour_points:
        outlet_labels = [
            f"#{i + 1}: ({pt['row']}, {pt['col']}) — {pt['kind']} [acc={pt['accumulation']:.0f}]"
            for i, pt in enumerate(pour_points)
        ]
        chosen_idx = st.selectbox(
            "Choose an outlet / pour point to delineate its upstream basin",
            range(len(pour_points)),
            format_func=lambda i: outlet_labels[i],
        )
        selected_outlet = pour_points[chosen_idx]
        watershed_mask = water_tool.delineate_watershed(
            direction_grid, selected_outlet["row"], selected_outlet["col"]
        )
        basin_cells = int(np.sum(watershed_mask))
        basin_pct = 100.0 * basin_cells / max(watershed_mask.size, 1)
        st.caption(
            f"Upstream basin covers **{basin_cells}** cells (**{basin_pct:.1f}%** of current grid) draining to row `{selected_outlet['row']}`, col `{selected_outlet['col']}`."
        )
    elif trace_basin and not pour_points:
        st.caption("No multi-cell border/sink outlets found on this slice yet.")

    flow_figure = water_tool.plot_flow_accumulation(
        flowAccumulation=accumulation_grid,
        flowDirection=direction_grid,
        cmap=water_palette,
        showContours=lines_on_flow,
        showValues=numbers_in_cells,
        show=False,
    )
    flow_figure = water_tool.overlay_drainage_features(
        flow_figure,
        stream_mask=stream_mask,
        pour_points=pour_points if show_pour_points else None,
        watershed_mask=watershed_mask,
    )
    st.pyplot(flow_figure)
    st.download_button(
        label="Download Flow & Drainage Map (PNG)",
        data=figure_to_png(flow_figure),
        file_name=f"{file_stem}_flow_drainage.png",
        mime="image/png",
    )
    plt.close(flow_figure)

with table_tab:
    st.subheader("Elevation Grid")
    st.dataframe(elevation)
    st.subheader("Steepest-Descent Flow Direction (1–8, 0 = Sink / Flat)")
    st.dataframe(direction_grid)
    st.subheader("Flow Accumulation (Contributing Cells)")
    st.dataframe(accumulation_grid)