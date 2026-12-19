/** @typedef {{type: "frame", positions: Float64Array} | {type: "status", value: string} | {type: "frames", value: number} | {type: "ready", value: null} | {type: "error", value: string}} WorkerMessage */

/** @type {HTMLParagraphElement} */
const status = document.querySelector("#nbody-status");
/** @type {SVGSVGElement} */
const svg = document.querySelector("#nbody-anim");
/** @type {HTMLButtonElement} */
const playButton = document.querySelector("#nbody-play");
/** @type {HTMLButtonElement} */
const pauseButton = document.querySelector("#nbody-pause");
/** @type {HTMLButtonElement} */
const rewindButton = document.querySelector("#nbody-rewind");
/** @type {HTMLInputElement} */
const seek = document.querySelector("#nbody-seek");
/** @type {Worker|null} */
let worker = null;

const COLORS = ["#f4c542", "#75b8ff", "#ff8c69", "#a58cff", "#62c98d"];
const NAMES = ["Sun", "Jupiter", "Saturn", "Uranus", "Neptune"];
const GRID_VALUES = [-1, -0.5, 0, 0.5, 1];

class OrbitView {
    /**
     * @param {SVGSVGElement} svg
     * @param {HTMLInputElement} seek
     * @param {{play: HTMLButtonElement, pause: HTMLButtonElement, rewind: HTMLButtonElement}} buttons
     */
    constructor(svg, seek, buttons) {
        this.svg = svg;
        this.seek = seek;
        this.buttons = buttons;
        this.frames = [];
        this.index = 0;
        this.playing = false;
        this.userControlled = false;
        this.yaw = -0.65;
        this.pitch = 0.45;
        this.zoom = 1;
        this.bounds = Array.from({ length: 3 }, () => [Infinity, -Infinity]);
        this.lastStep = 0;
        this.trails = [];
        this.points = [];
        this.grid = [];
        /** @type {[number, number]} */
        this.pointer = [0, 0];
        this.dragging = false;
        this.tick = this.tick.bind(this);
        const namespace = "http://www.w3.org/2000/svg";
        for (const [index, name] of NAMES.entries()) {
            const trail = document.createElementNS(namespace, "path");
            trail.setAttribute("stroke", COLORS[index]);
            trail.setAttribute("stroke-width", "1.5");
            trail.setAttribute("opacity", "0.65");
            svg.querySelector('[data-role="trails"]').append(trail);
            this.trails.push(trail);

            const point = document.createElementNS(namespace, "circle");
            point.setAttribute("fill", COLORS[index]);
            point.setAttribute("r", String(index === 0 ? 7 : 3.5));
            const title = document.createElementNS(namespace, "title");
            title.textContent = name;
            point.append(title);
            svg.querySelector('[data-role="bodies"]').append(point);
            this.points.push(point);
        }
        for (const value of GRID_VALUES) {
            for (const horizontal of [true, false]) {
                const path = document.createElementNS(namespace, "path");
                svg.querySelector('[data-role="grid"]').append(path);
                this.grid.push({ path, value, horizontal });
            }
        }
        svg.addEventListener("pointerdown", (event) => this.dragStart(event));
        svg.addEventListener("pointermove", (event) => this.drag(event));
        svg.addEventListener("pointerup", () => { this.dragging = false; });
        svg.addEventListener("wheel", (event) => this.wheel(event), { passive: false });
        svg.addEventListener("keydown", (event) => this.key(event));
    }

    /** @param {Float64Array} positions */
    append(positions) {
        this.frames.push(positions);
        for (let body = 0; body < NAMES.length; body++) {
            for (let axis = 0; axis < 3; axis++) {
                const value = positions[body * 3 + axis];
                this.bounds[axis][0] = Math.min(this.bounds[axis][0], value);
                this.bounds[axis][1] = Math.max(this.bounds[axis][1], value);
            }
        }
        this.buttons.rewind.disabled = false;
        this.seek.disabled = false;
        if (!this.userControlled) {
            this.index = this.frames.length - 1;
            this.draw();
        }
    }

    /** @param {number[]} point @returns {[number, number]} */
    projectPoint(point) {
        const [x, y, z] = point;
        const xx = x * Math.cos(this.yaw) - y * Math.sin(this.yaw);
        const yy = x * Math.sin(this.yaw) + y * Math.cos(this.yaw);
        const vertical = yy * Math.cos(this.pitch) - z * Math.sin(this.pitch);
        const depth = yy * Math.sin(this.pitch) + z * Math.cos(this.pitch);
        const perspective = 3 / (3 + depth);
        const size = 570 * 0.38 * this.zoom * perspective;
        return [380 + xx * size, 285 - vertical * size];
    }

    /**
     * @param {Float64Array} position
     * @param {number} body
     * @returns {[number, number]}
     */
    project(position, body) {
        return this.projectPoint([0, 1, 2].map((axis) => {
            const [min, max] = this.bounds[axis];
            return max === min ? 0 : (position[body * 3 + axis] - min) / (max - min) * 2 - 1;
        }));
    }

    drawGrid() {
        if (this.frames.length < 8) return;
        const point = (frame, body) => [0, 1, 2].map((axis) => {
            const [min, max] = this.bounds[axis];
            return (frame[body * 3 + axis] - min) / (max - min) * 2 - 1;
        });
        const center = point(this.frames[0], 0);
        const direction = (frame) => point(frame, 1).map((value, axis) => value - center[axis]);
        const a = direction(this.frames[0]);
        const b = direction(this.frames[7]);
        const cross = [
            a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0],
        ];
        const length = (vector) => Math.hypot(...vector);
        const unit = (vector) => vector.map((value) => value / length(vector));
        const normal = unit(cross);
        const u = unit(a);
        const v = unit([normal[1] * u[2] - normal[2] * u[1],
            normal[2] * u[0] - normal[0] * u[2],
            normal[0] * u[1] - normal[1] * u[0]]);
        const at = (x, y) => center.map((value, axis) => value + x * u[axis] + y * v[axis]);
        for (const { path, value, horizontal } of this.grid) {
            const endpoints = horizontal ? [at(-1, value), at(1, value)]
                : [at(value, -1), at(value, 1)];
            const [start, end] = endpoints.map((p) => this.projectPoint(p));
            path.setAttribute("d", `M${start}L${end}`);
        }
    }

    /** @returns {void} */
    draw() {
        this.drawGrid();
        if (!this.frames.length) return;
        for (let body = 0; body < NAMES.length; body++) {
            this.trails[body].setAttribute("d", this.frames
                .slice(0, this.index + 1)
                .map((frame, index) => {
                    const [x, y] = this.project(frame, body);
                    return `${index ? "L" : "M"}${x},${y}`;
                })
                .join(" "));
            const [x, y] = this.project(this.frames[this.index], body);
            this.points[body].setAttribute("cx", String(x));
            this.points[body].setAttribute("cy", String(y));
        }
        this.seek.value = String(this.index);
    }

    /** @param {boolean} value */
    setPlaying(value) {
        this.playing = value;
        this.buttons.play.disabled = value;
        this.buttons.pause.disabled = !value;
    }

    /** @returns {void} */
    rewind() {
        this.userControlled = true;
        this.setPlaying(false);
        this.index = 0;
        this.draw();
    }

    /** @returns {void} */
    scrub() {
        this.userControlled = true;
        this.setPlaying(false);
        this.index = Number(this.seek.value);
        this.draw();
    }

    /** @returns {void} */
    ready() {
        if (!this.userControlled) {
            this.index = 0;
            this.setPlaying(true);
            this.draw();
        }
        requestAnimationFrame(this.tick);
    }

    /** @param {number} now */
    tick(now) {
        if (this.playing && now - this.lastStep >= 30) {
            this.lastStep = now;
            this.index = (this.index + 1) % this.frames.length;
            this.draw();
        }
        requestAnimationFrame(this.tick);
    }

    /** @param {PointerEvent} event */
    dragStart(event) {
        this.userControlled = true;
        this.setPlaying(false);
        this.dragging = true;
        this.pointer = [event.clientX, event.clientY];
        this.svg.setPointerCapture(event.pointerId);
    }

    /** @param {PointerEvent} event */
    drag(event) {
        if (!this.dragging) return;
        this.yaw += (event.clientX - this.pointer[0]) * 0.01;
        this.pitch = Math.max(-1.2, Math.min(1.2,
            this.pitch + (event.clientY - this.pointer[1]) * 0.01));
        this.pointer = [event.clientX, event.clientY];
        this.draw();
    }

    /** @param {WheelEvent} event */
    wheel(event) {
        event.preventDefault();
        this.zoom = Math.max(0.5, Math.min(3, this.zoom * Math.exp(-event.deltaY / 500)));
        this.draw();
    }

    /** @param {KeyboardEvent} event */
    key(event) {
        if (event.key === "ArrowLeft") this.yaw -= 0.1;
        else if (event.key === "ArrowRight") this.yaw += 0.1;
        else if (event.key === "ArrowUp") this.pitch -= 0.1;
        else if (event.key === "ArrowDown") this.pitch += 0.1;
        else return;
        event.preventDefault();
        this.draw();
    }
}

const view = new OrbitView(svg, seek, {
    play: playButton,
    pause: pauseButton,
    rewind: rewindButton,
});

/** @param {MessageEvent<WorkerMessage>} event */
function onMessage({ data }) {
    if (data.type === "frame") view.append(data.positions);
    else if (data.type === "status") status.textContent = data.value;
    else if (data.type === "error") {
        status.textContent = data.value;
        view.setPlaying(false);
        playButton.disabled = true;
        pauseButton.disabled = true;
        worker?.terminate();
    } else if (data.type === "frames") {
        seek.max = String(data.value - 1);
    } else if (data.type === "ready") {
        worker?.terminate();
        view.ready();
    }
}

function start() {
    if (worker) return;
    worker = new Worker(new URL("./nbody_worker.mjs", import.meta.url), {
        type: "module",
    });
    worker.addEventListener("message", onMessage);
    worker.addEventListener("error", (event) => {
        status.textContent = "Worker error: " + event.message;
        playButton.disabled = true;
        pauseButton.disabled = true;
    });
}

playButton.addEventListener("click", () => view.setPlaying(true));
pauseButton.addEventListener("click", () => view.setPlaying(false));
rewindButton.addEventListener("click", () => view.rewind());
seek.addEventListener("input", () => view.scrub());
const observer = new IntersectionObserver((entries) => {
    if (!entries.some((entry) => entry.isIntersecting)) return;
    start();
    observer.disconnect();
});
observer.observe(svg);
