import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.mjs";

const PYODIDE_BASE = "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";
const PYTHON_URL = new URL("./nbody_worker.py", import.meta.url);

/** @typedef {{type: "frame", positions: Float64Array} | {type: "status", value: string} | {type: "frames", value: number} | {type: "ready", value: null} | {type: "error", value: string}} WorkerMessage */

/**
 * @param {string} type
 * @param {*} value
 */
function emit(type, value) {
    if (type === "frame") {
        const positions = value.toJs({ create_pyproxies: false });
        self.postMessage(/** @type {WorkerMessage} */ ({ type, positions }), [positions.buffer]);
        return;
    }
    self.postMessage(/** @type {WorkerMessage} */ ({ type, value }));
}

self.addEventListener("unhandledrejection", (event) => {
    self.postMessage({ type: "error", value: String(event.reason) });
});

try {
    const [pyodide, response] = await Promise.all([
        loadPyodide({ indexURL: PYODIDE_BASE }),
        fetch(PYTHON_URL),
    ]);
    if (!response.ok) throw new Error(`Python worker: ${response.status}`);
    await pyodide.loadPackage(["numpy"]);
    await pyodide.runPythonAsync(await response.text());
    const main = pyodide.globals.get("main");
    try {
        main(emit);
    } finally {
        main.destroy();
    }
} catch (error) {
    self.postMessage({ type: "error", value: String(error) });
}
