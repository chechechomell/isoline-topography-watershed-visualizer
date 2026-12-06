# Isoline Topography & Watershed Visualizer

Upload an elevation map and instantly see **the shape of the land** (contour lines) and **where rainwater would run** (streams, outlets and watersheds). No GIS software needed, just a browser!

![Screenshot of the Whole App](assets/screenshots/appoverview.png)

## What You Can Do With It

- **Draw contour maps** (isolines) from elevation data, with color-filled height bands.
- **Trace water flow**: see which parts of the land collect the most water.
- **Find streams, outlets and watersheds**: highlight main drainage channels, mark where water leaves the area, and outline everything that drains to a chosen outlet.
- **Open the area in Google Maps** with one click, when your data has real-world coordinates (GeoTIFF files, or point tables with latitude/longitude columns).
- **Jump to any place by its coordinates**: type a latitude and longitude and the app crops a big GeoTIFF around it for you.
- **Use your own data** (grid CSV/TXT, scattered point table, or GeoTIFF) or just try the built-in sample.
- **Visualize real Elevation Data Files from NASA EarthData website** and use it on my app! (tutorial provided below)
- **Download** any map as a PNG image.

## Quick Start

You need **Python 3.10 or newer**.

```text
uv venv
uv pip install -r requirements.txt
uv run streamlit run app.py
```

Orr if you prefer standard Python:

```text
python -m venv .venv
pip install -r requirements.txt
streamlit run app.py
```

Your browser opens at `http://localhost:8501`. With no file uploaded, the app shows a tiny built-in sample terrain, so you can click and play around right away.

![Command Line Run Streamlit Screenshot](assets/screenshots/streamlitrun.png)

> **GeoTIFF files** support uses `rasterio`, which is included in `requirements.txt`. The fallback reader `tifffile` can only open compressed files such as the sample tile if `imagecodecs` is also installed. The Google Maps link and Jump to a Location for GeoTIFFs also need `rasterio`.

## Key Ideas in Plain Words

| Term | What it means |
|---|---|
| **Elevation** | How high a spot of land is. The app works with a grid where every square holds one height. |
| **Contour line (isoline)** | A line joining points of the same height. Picture slicing a hill into layers like a cake and tracing each cut. Lines close together mean a steep slope, lines far apart mean flat ground. |
| **Flow direction** | For each square, which of its 8 neighbors is the steepest way downhill. Water is assumed to follow it. |
| **Flow accumulation** | How many squares drain through a given square (counting itself). A high number means water gathers there, like a stream or gully. |
| **Pour point (outlet)** | A square where lots of water leaves the map edge or collects in a low spot. |
| **Watershed (basin)** | All the squares whose water ends up at one chosen outlet. |

![Simple explanation of Contour Line Concept](assets/mindmaps/contour_lines_concept.png)

![Simple explanation of Flow Accumulation Concept](assets/mindmaps/flow_accumulation_concept.png)

## How to Use the App

1. **Load data** in the left sidebar (or keep the built-in sample). For a big GeoTIFF, type the coordinates of your place into **Jump to a Location** to crop around it.
2. **Check the summary numbers** at the top: grid size, lowest, highest and average elevation, and local peaks (how many squares share the highest value).
3. **Open in Google Maps** (if the button appears) to see where in the world your data is.
4. **Elevation Contours tab**: view the contour map and tweak the style.
5. **Water Flow & Drainage tab**: view the flow map, turn streams and outlets on or off, and pick an outlet to outline its watershed.
6. **Elevation & Flow Tables tab**: see the raw numbers behind both maps.
7. Use the **Download** buttons to save the maps as PNG files.

![Elevation Contours Tab with Summary Numbers](assets/screenshots/elevation_contours_tab.png)

![Water Flow & Drainage Tab with Outlet Dropdown and Upstream Basin Covers... Cells](assets/screenshots/waterflow_drainage_tab.png)

![Elevation & Flow Tables Tab](assets/screenshots/elevation_flowtables_tab.png)

## Controls Reference

### 1. Elevation Data

| Control | What it does | Tip |
|---|---|---|
| **Upload** | Accepts `.csv`, `.txt`, `.tif`, `.tiff`. | No upload = built-in sample terrain. |
| **How is your CSV/TXT organized?** | *2D Elevation Grid* if the file is already rows and columns of heights. *Scattered Point Table* if each row is one location with X, Y and height columns. | The app guesses *Point Table* for `.csv` and *Grid* for `.txt`. **Change it if the guess is wrong.** |
| **Value separator** | The character between numbers in a grid file. | Usually `,`. Use a space or `\t` for space/tab-separated text. |
| **X / Y / Z columns** | Which table columns hold the horizontal position, vertical position and elevation. | Common names are picked automatically. |
| **Latitude / Longitude columns** | Optional. Which columns hold real-world coordinates, used only for the Google Maps link. | Choose `(none)` if your table has no latitude/longitude. Projected coordinates (like `CoordX`/`CoordY`) will not work here. |
| **Grid width / height** | How many cells the point table is turned into (10 to 80). | More cells = finer detail but slower. |
| **How should points be turned into a grid?** | *Smooth Distance Blending (IDW)* estimates heights between points. *Grid Cell Average (Binned)* averages the points inside each cell. | IDW suits sparse points; Binned suits dense points. |
| **GeoTIFF crop & stride** | Cut out part of a big raster (row/column start and end) and skip pixels (stride). Each setting has a number box and a slider that stay in sync. | Big rasters are slow. Crop a small area, or raise the stride to cover a wide area coarsely. |
| **Jump to a Location** (GeoTIFF only) | Type a latitude and longitude and the app sets the crop for you (see section 6). | Much easier than working out row and column numbers by hand. |

![Sidebar 1. Elevation Data Section (After uploading a point table)](assets/screenshots/sidebar_1.png)

![Sidebar: GeoTiff Crop and Stride Section (After uploading a GeoTiff File)](assets/screenshots/sidebar_geotiffcropandstride.png)

### 2. Contour Map Style

| Control | What it does | Tip |
|---|---|---|
| **Color-fill elevation bands** | Shades the space between lines. | Turn off to see lines only. |
| **Contour spacing** | *Automatic* splits the height range evenly. *Fixed elevation step* draws a line every N height units. | Use a fixed step when you want round numbers. |
| **Elevation step between lines** | Height gap between lines in fixed mode (minimum 0.05). | Match it to your data: 10 is fine for hills, but tiny for river data measured in fractions of a meter. |
| **Number of contour levels** | How many lines or bands in automatic mode (4 to 20). | More levels = more detail. |
| **Elevation color scheme** | Color palette for the map. | *Cividis* is colorblind-safe. |

![Sidebar 2. Contour map style](assets/screenshots/sidebar_2.png)

| Color-fill turned ON | Color-fill turned OFF |
|---|---|
| ![Color-fill on](assets/exports/contours_filled.png) | ![Color-fill off](assets/exports/contours_lines.png) |

### 3. Water Flow Map Style

| Control | What it does | Tip |
|---|---|---|
| **Overlay elevation contour lines** | Draws orange height lines on the flow map. | Helps you see why water goes where it does. |
| **Show flow count numbers in cells** | Prints each cell's accumulation number. | Only readable on small grids (under about 15×15). |
| **Flow accumulation color scheme** | Palette for the flow map. | Darker always means more water. |

![Sidebar 3. Water flow map style](assets/screenshots/sidebar_3.png)

### 4. Drainage & Basin Extraction

| Control | What it does | Tip |
|---|---|---|
| **Highlight major drainage channels** | Marks the busiest cells with cyan squares. | These are your likely streams or gullies. |
| **Stream channel selectivity (top %)** | Keeps only cells above this percentile of flow (50 to 99). | Higher = only main channels; lower = small tributaries too. |
| **Mark outlet / pour points** | Shows red stars at the top 5 outlet candidates (map edge or low spots). | |
| **Trace upstream watershed** | Pick an outlet from the dropdown to outline its watershed with an orange dashed line. The app reports how many cells it covers and what percent of the grid that is. | Try each outlet in the dropdown and compare. |

![Sidebar 4. Drainage and Basin Extraction](assets/screenshots/sidebar_4.png)

| Stream channel selectivity 60% | Stream channel selectivity 95% |
|---|---|
| ![Selectivity 60%](assets/exports/selectivity60.png) | ![Selectivity 95%](assets/exports/selectivity95.png) |

### 5. Google Maps Link

| Control | What it does | Tip |
|---|---|---|
| **Open area in Google Maps** | A button under the summary numbers. It opens Google Maps (terrain view) in a new tab, centered on the area you are analyzing. | It only appears when the app knows where your data is on Earth (see below). |

When does the button appear?

| Your data | Button? | Details |
|---|---|---|
| **GeoTIFF** | Yes | Centers on the **cropped** window you chose. The zoom follows the crop size: a small crop zooms in close, the full tile zooms out. |
| **Point table with latitude and longitude columns** | Yes | Pick the latitude and longitude columns in the sidebar. Centers on the middle of the points used. |
| **Point table without latitude/longitude** | No | Projected coordinates like `CoordX`/`CoordY` cannot be used. |
| **Plain grid CSV/TXT** | No | These files only contain heights, so the app cannot tell where they are on Earth. |

![Google Maps Button and Coords](assets/screenshots/googlemapsbutton.png)

| Contour Map Generated | Its Location in GoogleMaps |
|---|---|
| ![contour map for gmaps](assets/screenshots/contourlineforgmaps.png) | ![location in gmaps](assets/screenshots/googlemapsview1.png) |

### 6. Jump to a Location (GeoTIFF only)

A single GeoTIFF tile is 3601 × 3601 pixels, so finding your place by row and column numbers is awkward. Instead, type its coordinates and the app does the math. This box appears in the sidebar, in the **GeoTIFF Crop & Stride** section, after you upload a GeoTIFF.

| Control | What it does | Tip |
|---|---|---|
| **Latitude, longitude** | The place to center on, for example `37.63169, 127.07744`. A comma or a space between the two numbers both work. | In Google Maps, right-click an **empty spot** on the map and click the numbers at the top of the menu to copy them. If you right-click a pin or a label, the numbers do not appear. |
| **Window size (cells)** | How many cells wide and tall the crop will be (10 to 500, default 80). | A bigger window shows more area but is slower. With a stride above 1, the analyzed grid is smaller than the window. |
| **Center crop on this location** | Fills in Row Start/End and Column Start/End so the crop is centered on your point. The Google Maps button then follows the new crop. | Check the result with the Google Maps button. |

**Example:** in an ASTER tile that covers Seoul (`N37E127`), typing `37.63169, 127.07744` (SeoulTech) with an 80-cell window crops about rows 1286 to 1366 and columns 239 to 319.

**What if the point is outside your file?** The app tells you which direction the point lies (north, south, east or west) and which ASTER tile to download. For example, Seoul City Hall (`37.5665, 126.9780`) is just west of tile `N37E127`, so the app suggests `N37E126`. Your current crop is left unchanged.

![Google Maps right-click menu with coordinates](assets/screenshots/googlemaps_coordinate.png)

![Jump to location box](assets/screenshots/jump_to_location.png)

![Outside of File Warning](assets/screenshots/outside_map.png)

## Try the Sample Data

Four ready-made files live in the `data/` folder.

| File | Type | How to load it |
|---|---|---|
| `sample_dem.csv` | A tiny 4×4 elevation grid with no header row. | Upload it, choose **2D Elevation Grid**, separator `,`. (It also loads by itself when nothing is uploaded.) |
| `atchaf_20210326_AirSWOT_L3.csv` | About 1,170 river water-surface measurements (AirSWOT, Atchafalaya basin, March 2021). | Keep **Scattered Point Table**. X = `CoordX`, Y = `CoordY`, Z = `water_surface_elevation_NAVD88`, Latitude = `latitude` and Longitude = `longitude` are picked for you. Heights only range from about 0.2 to 1.6 m, so use *Automatic* spacing or a fixed step around 0.1. The Maps button opens Louisiana. |
| `ASTGTMV003_N01W066_dem.tif` | A 3601 × 3601 pixel ASTER elevation tile (GeoTiff format) (about 1° × 1°). | Upload it, then use **GeoTIFF Crop & Stride**, or type a place inside the tile into **Jump to a Location**. The app starts with an 80×80 crop. Raise the stride to view a wider area at lower detail. |
| `Seoul_ASTGTMV003_N37E127_dem.tif` | Another ASTER elevation tile, but this one is in South Korea (GeoTiff format). | Upload it, then use **GeoTIFF Crop & Stride**, or type a place inside the tile into **Jump to a Location**. Try 37.63169, 127.07744 (SeoulTech) in Jump to a Location. |

## Where to Get Your Own Elevation Data! (NASA Earthdata)

A **Digital Elevation Model (DEM)** is a map where each pixel stores a height. NASA shares a free worldwide one, the **ASTER Global DEM (ASTGTM, version 3)**. It has about 30 m detail (1 arc-second) and covers latitudes from 83° N to 83° S. It is the same kind of file as `ASTGTMV003_N01W066_dem.tif` in this project.

**Website:** [NASA Earthdata](https://www.earthdata.nasa.gov/)

![NASA EarthData Website](assets/screenshots/earthdata_website.png)

### Step by step

> NASA updates its website from time to time, so button names and positions may differ slightly from the descriptions below.

**1. Make a free Earthdata account**

Go to [Earthdata Login registration](https://urs.earthdata.nasa.gov/users/new), fill in the form, and confirm your email. You need this account to download data.

![Earthdata make an account](assets/screenshots/earthdata_makeaccount.png)

**2. Open Earthdata Search and log in**

Open [search.earthdata.nasa.gov](https://search.earthdata.nasa.gov/) and log in with your new account (top right corner).

**3. Find the dataset**

Type `ASTGTM` into the search box and pick **ASTER Global Digital Elevation Model V003**.

![Find dataset 1](assets/screenshots/earthdata_search.png)
![Find dataset 2](assets/screenshots/earthdata_choose1.png)

**4. Choose your area**

Use the map tools on the left side of the map to draw a rectangle or point over the place you want, and zoom the map to your area. The results list then shows only the tiles that touch it. Each tile covers a 1° × 1° square, and its name tells you where it is. For example, **N01W066** is the tile whose south-west corner is 1° N, 66° W, so it covers 1° to 2° N and 66° to 65° W.

> **Not sure which tile you need?** Get your place's latitude and longitude from Google Maps, then round each number *down*. For latitude, 37.56° N becomes 37, so the tile starts with `N37`. For longitude, east values work the same way (126.97° E becomes 126, so `E126`). West values are negative, so rounding down goes to the next bigger number: 66.06° W is -66.06, which rounds down to -67, so `W067`. Southern latitudes work the same way with an `S`. So Seoul City Hall (37.57° N, 126.98° E) is in tile `N37E126`. The **Jump to a Location** box in the app also shows you the tile name if your point is outside the file you loaded.

![Find area 1](assets/screenshots/earthdata_choose2.png)
![Find area 2](assets/screenshots/earthdata_choose3.png)
![Find area 3](assets/screenshots/earthdata_choose4.png)

**5. Download the tile**

Click the download (arrow) button next to the tile you want, or use **Download All** for several tiles, then follow the download page. Each tile comes as separate files. **Download the one whose name ends in `_dem.tif`**. That is the elevation layer. The `_num` file is a different layer (how many scenes were used for each pixel) and is not elevation. NASA's own instructions say that you can follow the progress of downloads under **Download Status & History** in the user menu.

![Download Tile](assets/screenshots/earthdata_choose5.png)

If the download is refused, log in again and check that the data application is authorized in your Earthdata profile (**Applications → Authorized Apps → Approve More Applications**), as NASA's tutorials describe.

**6. Use it in the app**

Save the `.tif` file (for example in this project's `data/` folder), start the app, and upload it in the sidebar. Because one tile is 3601 × 3601 pixels, analyze just a small area: type your place's coordinates into **Jump to a Location**, or set the crop by hand with **GeoTIFF Crop & Stride**. Then press **Open area in Google Maps** to see where you are.

![DEM Data in Data Folder](assets/screenshots/demfile_in_datafiles.png)
![Upload DEM File into the App](assets/screenshots/uploadyourowndem.png)
![Uploaded your own DEM File](assets/screenshots/uploadedyourownfile.png)

### Good to know about this data

- Tiles overlap their neighbors by one pixel, which is why a tile is 3601 × 3601 instead of 3600 × 3600.
- ASTER GDEM v3 still contains some errors and artifacts, so treat results as a learning and exploration tool.
- Please credit the data! Citation: NASA/METI/AIST/Japan Spacesystems and U.S./Japan ASTER Science Team (2019). *ASTER Global Digital Elevation Model V003.* NASA Land Processes DAAC. https://doi.org/10.5067/ASTER/ASTGTM.003

### Other places to look

Other sites also offer free elevation data, for example [OpenTopography](https://opentopography.org/) and [USGS EarthExplorer](https://earthexplorer.usgs.gov/). Their rules and file formats differ, so check each site's instructions. Any GeoTIFF that opens with `rasterio` should work in this app.

## Reading the Results

**Contour map**

- Each line is one height. Labels show the elevation value.
- Color bands run from low to high according to the chosen palette.

**Flow & drainage map**

| Symbol | Meaning |
|---|---|
| Light to dark blue squares | Few to many contributing cells (log scale). Dark blue = water collects here. |
| Cyan squares | Major drainage channels (likely streams). |
| Red stars | Pour points / outlets. |
| Orange dashed outline | Upstream watershed of the selected outlet. |
| Thin orange lines | Elevation contours (optional overlay). |

The **Flow Direction** table uses codes 1 to 8 clockwise from north (1 = N, 2 = NE, 3 = E, 4 = SE, 5 = S, 6 = SW, 7 = W, 8 = NW). A **0** means the cell is a sink or flat spot with no lower neighbor.

![Water flow explanation](assets/screenshots/waterflow_explanation.png)

The 'Show Flow Count Numbers' feature which can be turned on at the sidebar will show a number in every square showing how many squares drain through it, itself included, so you can read the exact amount of water collecting there instead of guessing from the shade of blue.

![Show flow count numbers](assets/exports/show_flow_count_numbers.png)

## Troubleshooting

| Problem | Fix |
|---|---|
| "Failed to prepare elevation grid" | Check the file type setting (grid vs. point table) and the separator. |
| Grid file looks wrong or fails to load | Make sure every row has the same number of values and the separator matches. |
| GeoTIFF error about `rasterio` or `imagecodecs` | Run `pip install rasterio`. |
| No "Open area in Google Maps" button | Plain grid files have no location. For point tables, set the latitude and longitude columns (not `(none)`). For GeoTIFFs, make sure `rasterio` is installed and the file has location info. |
| Google Maps opens too close or too far | The zoom is an estimate from the size of your area. Zoom in or out on the Google Maps page. |
| Jump to a Location says the point is outside the file | Download the tile named in the message (see step 4 of the Earthdata guide), or type a place that lies inside the tile you loaded. |
| Jump to a Location asks for `latitude, longitude` | Type exactly two numbers, such as `37.5665, 126.9780`. Latitude comes first and must be between -90 and 90. |
| Can't see the coordinates in Google Maps | Right-click an empty spot on the map, not a pin or a label. The numbers are the first line of the menu, and clicking them copies them. |
| App is slow or freezes on a big GeoTIFF | Crop to a smaller area or increase the stride. Keep the analyzed grid small (a rough rule is under about 150 × 150 cells). |
| Contour lines look empty or cluttered | Adjust the step size to fit your data's height range. |
| Code changes don't show up | Stop Streamlit with `Ctrl+C` and start it again. A browser refresh does not reload edited modules. |

## Limitations

- The model sends water to the single steepest neighbor and does **not fill small pits**. In noisy data, some "outlets" can appear inside the map instead of at its edge.
- Cells on the map edge are always treated as possible outlets, even if water would continue flowing beyond the map.
- Point tables are converted to a coarse grid (at most 80 × 80), so fine detail is smoothed.
- The Google Maps link centers and zooms the map but cannot draw the outline of your area.
- Jump to a Location only works for GeoTIFF files that contain location information, and it centers to the nearest pixel (about 30 m for ASTER data). The tile name it suggests follows ASTER's naming, so it is only a hint for data from other sources.
- For now, the results are only for exploring and learning, not for engineering or flood-risk decisions.

---

## About This Project

### Why I Built It

I've loved geography since I was little. On road trips with my family, I always paid attention to the small details: the terrain, the road conditions and which direction we were heading. My parents say I have a good sense of direction, because I remember how to get to everyone's house, even the far ones!^^

In high school I wanted to study geography, but because of scholarship limits I had to take computer science instead. That was hard for me at first, but I kept going. Then I figured out that I could keep learning geography through my computer science degree. Every project I've made since then connects to geography, and for the first time I really love my degree and the projects I'm working on :)))

This project also comes from home. Flash floods happen often in my hometown, Kuala Lumpur, and I wanted to build something that could help with that problem. As I got into it, I realized that a tool that can truly help with flash floods needs far more advanced skills than I have as a second-year student. So this app is a first step: it shows the shape of the land and where rainwater would run, but it is not a flood prediction tool. I'm still learning, and I want to keep building on it.

### What I Learned

- **Python, for the first time.** This is my first project in Python, so I learned a lot: working with NumPy (grids of numbers), Matplotlib (drawing the maps) and Streamlit (building the web app), including how Streamlit keeps its state between clicks.
- **How NASA Earthdata works.** I learned how NASA stores and shares elevation data. You need a free Earthdata account, and the world is split into 1° × 1° tiles named after their south-west corner (like `N37E127`). Each tile comes with separate layers, such as the elevation file (`_dem`) and a different layer that counts how many satellite scenes were used (`_num`). The ASTER data was built from satellite images taken between 2000 and 2013, and it still has some errors, so it has to be used carefully and credited.
- **How a GeoTIFF is different from a CSV file.** A simple CSV only holds numbers, so it can't say where on Earth they are. A GeoTIFF also stores its location. I learned how latitude and longitude convert into row and column numbers, which is how the Jump to a Location box works.
- **Debugging real problems.** I ran into errors like a stale module that Streamlit did not reload, and a "tuple" error caused by one line I forgot to update. It was hard to find where the problem was because my code is long, especially `app.py`. Now I finally understand the joke that when you mess up one line, one hour isn't enough to fix it! xD
- **Git and GitHub.** I learned how to track my work and upload it using only VS Code and its terminal, with commands like `git status`, `git commit` and `git push`.

### What I Want to Learn Next

- Filling small pits in the terrain, so the water flow model is more realistic.
- Showing the watershed outline directly on a map.
- Learning more about hydrology, so I can get closer to a tool that really helps with flash floods in Kuala Lumpur.

---

## Project Documentation

### Overview
Topographic mapping and hydrological analysis are fundamental parts of geographic information systems (GIS). Understanding how land is shaped and how water flows across hills and valleys is usually done with expensive, complicated professional software. This project is a lightweight, interactive web tool that lets users load elevation data, measure the landscape, and view land shapes clearly on screen without any heavy mapping programs.

### Development Roadmap
**[DONE on 11.15!] Phase 1 [parser.py]: Core Data Ingestion & Architecture**
- Build the DigitalElevationModelParser class with pure NumPy grid loading and statistical summaries.
- Establish the version control workflow and project repository structure.

**[DONE on 11.22!] Phase 2 [contourgenerator.py]: 2D Isoline & Contour Generation**
- Implement Matplotlib contour mapping to render topographic height lines.

**[DONE on 11.27!] Phase 3 [watershedanalyzer.py]: Watershed Tracing Logic**
- Compute flow direction matrices and accumulation grids to trace drainage basins.

**[DONE on 12.06!] Phase 4 [app.py]: Streamlit Web Dashboard UI**
- Interactive web frontend for uploading custom DEM files, adjusting contour settings in real time, exploring streams, outlets and watersheds, opening the analyzed area in Google Maps, and jumping to any latitude/longitude inside a GeoTIFF.

### Tech Stack & Environment
![Tech Stack and Environment](assets/mindmaps/tech_stack.png)

### Project Classes & Methods
![Project Classes and Methods](assets/mindmaps/classes_and_methods.png)
![Project Classes and Methods for App.py](assets/mindmaps/classes_and_methods_apppy.png)

### File Directory & Structure
![File Directory and Structure](assets/mindmaps/file_directory.png)

### Source Code Files and Their Roles
![Source Code Files & Their Roles](assets/mindmaps/source_code_roles.png)

### Phase 2 Sample Data Output: 2D Topographic Isolines Output 
![Phase 2 Output Sample 1](assets/phase2/2.2_test_levels=8.png)
This is a output sample (square-grid) of when Phase 2 (contourgenerator.py) was tested!
![Phase 2 Output Sample 2](assets/phase2/2.2_trial_with_non_square_grid_(4rowx6column).png)
This is also an output sample (non square-grid) of when Phase 2 (contourgenerator.py) was tested!

### Phase 3: Flow Accumulation and Elevation Contours Output (Sample Data)
![Phase 3 Output Sample 1](assets/phase3/3.3_trial_with_contour_overlay.png)
This is a output sample (square-grid) of when Phase 3 (watershedanalyzer.py) was tested!
![Phase 3 Output Sample 2](assets/phase3/3.3_trial_with_non-square_grid.png)
This is a output sample (non square-grid) of when Phase 3 (watershedanalyzer.py) was tested!

### Running the Individual Modules
Each module has a small test block you can run on its own:

```text
uv run python parser.py
uv run python contourgenerator.py
uv run python watershedanalyzer.py
```

## License
This project is open-source and available under the terms of the MIT License.