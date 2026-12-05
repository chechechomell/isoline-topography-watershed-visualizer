#watershedanalyzer.py 25101198 체 아담 하리스 빈 체 모하마드 슈크리

from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from matplotlib.lines import Line2D

from parser import DigitalElevationModelParser

#D8 neighbor offset : (rowDelta, columnDelta, directionCode)
D8_NEIGHBORS = (
    (-1, 0, 1),   #north
    (-1, 1, 2),   #northeast
    (0, 1, 3),    #east
    (1, 1, 4),    #southeast
    (1, 0, 5),    #south
    (1, -1, 6),   #southwest
    (0, -1, 7),   #west
    (-1, -1, 8),  #northwest
)

#map D8 direction code -> (rowDelta, columnDelta)
D8_CODE_TO_OFFSET = {
    1: (-1, 0),   #north
    2: (-1, 1),   #northeast
    3: (0, 1),    #east
    4: (1, 1),    #southeast
    5: (1, 0),    #south
    6: (1, -1),   #southwest
    7: (0, -1),   #west
    8: (-1, -1),  #northwest
}

#calculate D8 flow direction and flow accumulation from a 2D elevation grid
class WatershedAnalyzer:

    def __init__(self, elevationGrid: np.ndarray) -> None:
        if elevationGrid.ndim != 2:
            raise ValueError("Elevation grid must be a 2D NumPy array!!! try again!")
        self.elevationGrid = np.asarray(elevationGrid, dtype=float)
        self.rowsNum, self.columnsNum = self.elevationGrid.shape

    #return a 2D grid of D8 direction codes (1 to8) ORRRR 0 if no lower neighbor exist
    def compute_flow_direction(self) -> np.ndarray:
        flowDirection = np.zeros((self.rowsNum, self.columnsNum), dtype=np.int8)
        steepestDrop = np.zeros((self.rowsNum, self.columnsNum), dtype=float)

        for rowIndex in range(self.rowsNum):
            for columnIndex in range(self.columnsNum):
                centerElevation = self.elevationGrid[rowIndex, columnIndex]

                for rowDelta, columnDelta, directionCode in D8_NEIGHBORS:
                    neighborRow = rowIndex + rowDelta
                    neighborColumn = columnIndex + columnDelta

                    if 0 <= neighborRow < self.rowsNum and 0 <= neighborColumn < self.columnsNum:
                        neighborElevation = self.elevationGrid[neighborRow, neighborColumn]
                        stepDistance = np.hypot(rowDelta, columnDelta)
                        slopeDrop = (centerElevation - neighborElevation) / stepDistance

                        if slopeDrop > steepestDrop[rowIndex, columnIndex]:
                            steepestDrop[rowIndex, columnIndex] = slopeDrop
                            flowDirection[rowIndex, columnIndex] = directionCode

        return flowDirection

    #return a 2D grid counting upstream contributing cells (plus self) per cell
    def compute_flow_accumulation(self, flowDirection: np.ndarray) -> np.ndarray:
        if flowDirection.shape != self.elevationGrid.shape:
            raise ValueError("Flow direction grid must match elevation grid shape!!")

        flowAccumulation = np.ones((self.rowsNum, self.columnsNum), dtype=np.int32)

        #process cells from highest elevation to lowest so upstream flow arrives first
        sortedFlatIndices = np.argsort(self.elevationGrid, axis=None)[::-1]

        for flatIndex in sortedFlatIndices:
            rowIndex, columnIndex = np.unravel_index(flatIndex, (self.rowsNum, self.columnsNum))
            dirCode = int(flowDirection[rowIndex, columnIndex])

            if dirCode in D8_CODE_TO_OFFSET:
                rowDelta, colDelta = D8_CODE_TO_OFFSET[dirCode]
                nextRow = rowIndex + rowDelta
                nextCol = columnIndex + colDelta

                if 0 <= nextRow < self.rowsNum and 0 <= nextCol < self.columnsNum:
                    flowAccumulation[nextRow, nextCol] += flowAccumulation[rowIndex, columnIndex]

        return flowAccumulation

    #plot flow accumulation with elevation contour and cell count overlays
    def plot_flow_accumulation(
        self,
        flowAccumulation: np.ndarray | None = None,
        flowDirection: np.ndarray | None = None,
        cmap: str = "Blues",
        title: str = "D8 Flow Accumulation & Elevation Contours",
        showContours: bool = True, #contourswitchh
        showValues: bool = True,
        outputPath: str | Path | None = None,
        show: bool = True,
    ) -> plt.Figure:
        
        if flowAccumulation is None:
            flowAccumulation = self.compute_flow_accumulation(flowDirection=flowDirection)
        elif flowAccumulation.shape != self.elevationGrid.shape:
            raise ValueError("Flow accumulation grid must match elevation grid shape!!")

        xCoordinates = np.arange(self.columnsNum)
        yCoordinates = np.arange(self.rowsNum)
        xGrid, yGrid = np.meshgrid(xCoordinates, yCoordinates)

        accumulationFigure, accumulationAxes = plt.subplots(figsize=(8, 6))
        maxAccumulation = max(int(np.max(flowAccumulation)), 2)

        accumulationMesh = accumulationAxes.pcolormesh(
            xGrid,
            yGrid,
            flowAccumulation,
            norm=LogNorm(vmin=1, vmax=maxAccumulation),
            cmap=cmap,
            shading="nearest",
        )

        accumulationFigure.colorbar(
            accumulationMesh, ax=accumulationAxes, label="Contributing Cells (Log Scale)"
        )

        if showContours:
            contourLines = accumulationAxes.contour(
                xGrid,
                yGrid,
                self.elevationGrid,
                levels=6,
                colors="darkorange",
                linewidths=1.2,
                alpha=0.85,
            )
            accumulationAxes.clabel(contourLines, inline=True, fontsize=8, fmt="%.0f")

        if showValues:
            midpointLog = np.sqrt(maxAccumulation)
            for rowIndex in range(self.rowsNum):
                for columnIndex in range(self.columnsNum):
                    cellValue = int(flowAccumulation[rowIndex, columnIndex])
                    textColor = "white" if cellValue >= midpointLog else "black"
                    accumulationAxes.text(
                        columnIndex,
                        rowIndex,
                        str(cellValue),
                        ha="center",
                        va="center",
                        fontsize=9,
                        fontweight="bold",
                        color=textColor,
                    )

        accumulationAxes.set_xticks(xCoordinates)
        accumulationAxes.set_yticks(yCoordinates)
        accumulationAxes.set_xlim(-0.5, self.columnsNum - 0.5)
        accumulationAxes.set_ylim(-0.5, self.rowsNum - 0.5)
        accumulationAxes.set_title(title)
        accumulationAxes.set_xlabel("X Grid Index")
        accumulationAxes.set_ylabel("Y Grid Index")
        accumulationAxes.set_aspect("equal", adjustable="box")
        accumulationFigure.tight_layout()

        if outputPath is not None:
            outputFile = Path(outputPath)
            outputFile.parent.mkdir(parents=True, exist_ok=True)
            accumulationFigure.savefig(outputFile, dpi=150)

        if show:
            plt.show()

        return accumulationFigure

    def extract_stream_network(self, flow_accumulation, threshold=None, quantile=0.90):
        flow_values = np.asarray(flow_accumulation, dtype=float)
        if flow_values.size == 0:
            return np.zeros_like(flow_values, dtype=bool)

        if threshold is None:
            limit = float(np.quantile(flow_values, np.clip(quantile, 0.0, 1.0)))
        else:
            limit = float(threshold)

        final_limit = max(limit, 2.0) if np.max(flow_values) >= 2.0 else limit
        return flow_values >= final_limit

    def find_pour_points(self, flow_accumulation, flow_direction, top_n=3, min_accumulation=2.0):
        flow_values = np.asarray(flow_accumulation, dtype=float)
        direction_codes = np.asarray(flow_direction, dtype=int)
        row_count, col_count = flow_values.shape

        edge_cells = np.zeros((row_count, col_count), dtype=bool)
        edge_cells[0, :] = True
        edge_cells[-1, :] = True
        edge_cells[:, 0] = True
        edge_cells[:, -1] = True

        sink_cells = direction_codes == 0
        possible_cells = (edge_cells | sink_cells) & (flow_values >= float(min_accumulation))

        found_rows, found_cols = np.where(possible_cells)
        if len(found_rows) == 0:
            return []

        flow_scores = flow_values[found_rows, found_cols]
        ranking = np.argsort(-flow_scores)

        results = []
        for pick in ranking[: max(1, int(top_n))]:
            row_pos = int(found_rows[pick])
            col_pos = int(found_cols[pick])
            results.append(
                {
                    "row": row_pos,
                    "col": col_pos,
                    "accumulation": float(flow_values[row_pos, col_pos]),
                    "kind": "Sink / Basin Low" if sink_cells[row_pos, col_pos] else "Grid Edge Outlet",
                }
            )
        return results

    def delineate_watershed(self, flow_direction, outlet_row, outlet_col):
        direction_codes = np.asarray(flow_direction, dtype=int)
        row_count, col_count = direction_codes.shape

        if not (0 <= outlet_row < row_count and 0 <= outlet_col < col_count):
            raise ValueError("Outlet coordinates are outside grid bounds.")

        in_basin = np.zeros((row_count, col_count), dtype=bool)
        in_basin[outlet_row, outlet_col] = True
        to_visit = [(int(outlet_row), int(outlet_col))]

        while to_visit:
            now_row, now_col = to_visit.pop()

            for row_shift in (-1, 0, 1):
                for col_shift in (-1, 0, 1):
                    if row_shift == 0 and col_shift == 0:
                        continue
                    next_row, next_col = now_row + row_shift, now_col + col_shift
                    if not (0 <= next_row < row_count and 0 <= next_col < col_count) or in_basin[next_row, next_col]:
                        continue

                    direction = int(direction_codes[next_row, next_col])
                    move = D8_CODE_TO_OFFSET.get(direction)
                    if move is not None and (next_row + move[0] == now_row) and (next_col + move[1] == now_col):
                        in_basin[next_row, next_col] = True
                        to_visit.append((next_row, next_col))

        return in_basin    

    def overlay_drainage_features(
        self,
        fig,
        stream_mask=None,
        pour_points=None,
        watershed_mask=None,
    ):
        plot_area = fig.axes[0] if fig.axes else fig.add_subplot(111)
        has_basin = watershed_mask is not None and np.any(watershed_mask)
        has_streams = stream_mask is not None and np.any(stream_mask)

        if has_basin:
            padded_mask = np.pad(watershed_mask.astype(float), 1, constant_values=0.0)
            padded_x = np.arange(-1, watershed_mask.shape[1] + 1)
            padded_y = np.arange(-1, watershed_mask.shape[0] + 1)
            plot_area.contour(
                padded_x,
                padded_y,
                padded_mask,
                levels=[0.5],
                colors=["#ff7b00"],
                linewidths=2.0,
                linestyles="--",
                zorder=4,
            )

        if has_streams:
            stream_rows, stream_cols = np.where(stream_mask)
            plot_area.scatter(
                stream_cols,
                stream_rows,
                c="#00e5ff",
                s=90,
                marker="s",
                edgecolors="none",
                alpha=0.85,
                zorder=5,
                label="Major Drainage Channel",
            )

        if pour_points:
            outlet_rows = [point["row"] for point in pour_points]
            outlet_cols = [point["col"] for point in pour_points]
            plot_area.scatter(
                outlet_cols,
                outlet_rows,
                c="#ff1744",
                s=50,
                marker="*",
                edgecolors="black",
                linewidths=0.6,
                zorder=6,
                label="Pour Point / Outlet",
            )

        if has_streams or pour_points or has_basin:
            legend_items, legend_names = plot_area.get_legend_handles_labels()
            if has_basin:
                legend_items.append(Line2D([0], [0], color="#ff7b00", linewidth=2.0, linestyle="--"))
                legend_names.append("Upstream Watershed")
            if legend_names:
                plot_area.legend(
                    legend_items,
                    legend_names,
                    loc="upper center",
                    frameon=True,
                    facecolor="white",
                    framealpha=0.85,
                    bbox_to_anchor=(0.5, -0.18),
                    ncol=3
)

        return fig


if __name__ == "__main__":
    sampleFile = Path("data/sample_dem.csv")
    if sampleFile.exists():
        demParser = DigitalElevationModelParser(sampleFile)
        grid = demParser.load_elevation_grid()
    else:
        grid = np.array(
            [
                [100, 105, 120, 110],
                [95, 150, 180, 115],
                [90, 130, 140, 100],
                [85, 88, 92, 95],
            ],
            dtype=float,
        )

    analyzer = WatershedAnalyzer(grid)
    flowDirectionGrid = analyzer.compute_flow_direction()
    flowAccumulationGrid = analyzer.compute_flow_accumulation(flowDirectionGrid)
    print("Elevation Grid :\n", grid)
    print("Flow Direction Grid (D8 codes 1-8, 0=sink/flat) :\n", flowDirectionGrid)
    print("Flow Accumulation Grid :\n", flowAccumulationGrid)

    analyzer.plot_flow_accumulation(flowAccumulationGrid)