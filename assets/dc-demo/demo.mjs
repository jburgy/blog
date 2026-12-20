const root = document.querySelector(".dc-demo");
if (!root) {
    throw new Error("dc.js demo mount point not found");
}

root.innerHTML = `
    <h2>Nasdaq 100 Index 1985/11/01-2012/06/29</h2>
    <div class="dc-demo-row">
        <div id="yearly-bubble-chart" class="dc-chart">
            <strong>Yearly Performance</strong>
            (radius: fluctuation/index ratio, color: gain/loss)
            <a class="reset" href="#" style="display:none">reset</a>
            <div class="clearfix"></div>
        </div>
    </div>
    <div class="dc-demo-row">
        <div id="gain-loss-chart">
            <strong>Days by Gain/Loss</strong>
            <a class="reset" href="#" style="display:none">reset</a>
            <div class="clearfix"></div>
        </div>
        <div id="quarter-chart">
            <strong>Quarters</strong>
            <a class="reset" href="#" style="display:none">reset</a>
            <div class="clearfix"></div>
        </div>
        <div id="day-of-week-chart">
            <strong>Day of Week</strong>
            <a class="reset" href="#" style="display:none">reset</a>
            <div class="clearfix"></div>
        </div>
        <div id="fluctuation-chart">
            <strong>Days by Fluctuation(%)</strong>
            <span class="reset" style="display:none">
                range: <span class="filter"></span>
            </span>
            <a class="reset" href="#" style="display:none">reset</a>
            <div class="clearfix"></div>
        </div>
    </div>
    <div class="dc-demo-row">
        <div id="monthly-move-chart">
            <strong>Monthly Index Abs Move & Volume/500,000 Chart</strong>
            <span class="reset" style="display:none">
                range: <span class="filter"></span>
            </span>
            <a class="reset" href="#" style="display:none">reset</a>
            <div class="clearfix"></div>
        </div>
    </div>
    <div class="dc-demo-row">
        <div id="monthly-volume-chart"></div>
        <p class="muted dc-demo-range">select a time range to zoom in</p>
    </div>
    <div class="dc-demo-row">
        <div class="dc-data-count">
            <span class="filter-count"></span> selected out of
            <span class="total-count"></span> records |
            <a href="#">Reset All</a>
        </div>
        <table class="table table-hover dc-data-table"></table>
    </div>
`;

const script = document.createElement("script");
script.type = "py";
script.src = new URL("./main.py", import.meta.url).href;
script.setAttribute("config", new URL("./pyscript.toml", import.meta.url).href);
root.append(script);
await import("https://pyscript.net/releases/2026.7.3/core.js");
