import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

const LANG = (navigator.language || "en").toLowerCase().startsWith("es") ? "es" : "en";
const TEXT = {
  en: {
    menu: "OnCloud", changeContext: "Change Context…", sceneBuilder: "Scene Builder", openFile: "Open File",
    saveFile: "Save File", import: "Import", export: "Export", render: "Render", update: "Update",
    submit: "Submit for Review", utilities: "Utilities", openFolder: "Open work folder", copyPath: "Copy work folder path",
    sendToFarm: "Send to Farm…", savePreset: "Save as Preset…", support: "Support…", panel: "OnCloud",
    details: "Details", browser: "Open in Project Browser", noContext: "No task yet: choose one with Change Context…",
    file: "File", entity: "Entity", task: "Task", project: "Project", frames: "Frames", status: "Status",
    copied: "Path copied", failed: "OnCloud could not do that: ",
    version: "Version", follows: "follows", noVersion: "Save File first: the Run renders into the version of the workfile.",
    noRender: "Add «OnCloud · Render» (OnCloud › Export › Render) to render into a version.",
    publish: "1 · Publish", review: "2 · Review", finalize: "3 · Finalize", ready: "Ready", done: "Done",
    notDone: "Not done", submitted: "Submitted", notSubmitted: "Not submitted", nextRun: "Next Run",
    newPack: "new pack", overwrite: "overwrite", overwriteWarning: "The Run renders over its contents.",
    eachRun: "Create new pack each Run", packs: "Packs in this version", noPacks: "No packs yet: Run renders the first.",
    sameAs: "same settings as {pack}", firstPack: "first pack", graphChanged: "graph changed", modelsChanged: "models changed",
    inputsChanged: "inputs changed", overwriteTitle: "Render over its contents?",
    overwriteQuestion: "The folder of {pack} already exists. Render over its contents?", runCancelled: "Run cancelled: nothing was rendered.",
    runDone: "{pack} rendered into {version} ({frames} frames)", runFailed: "The Run did not finish; nothing was registered.",
    runCancelledEngine: "The Run was cancelled; nothing was registered.", pack: "Pack", provenance: "AI provenance",
    kind: "Pack class", status: "Status", rendered: "Rendered", run: "Run", models: "Models", seed: "Seed",
    params: "Parameters", graph: "Graph", inputs: "Inputs", aiClass: "AI class", workfile: "Workfile",
    changes: "What changed", compare: "Compare with", openGraph: "Open graph", close: "Close",
    colour: "Colour", colourAlpha: "Colour + alpha", depth: "Depth", alphaOnly: "Alpha only", half: "Half", float: "Float",
    more: "More", newDestination: "new", overwrites: "overwrites", noDestination: "Save File first to see where the Run lands",
    useSaveFile: "Use OnCloud Save File for a new version",
  },
  es: {
    menu: "OnCloud", changeContext: "Cambiar contexto…", sceneBuilder: "Scene Builder", openFile: "Abrir archivo",
    saveFile: "Guardar archivo", import: "Importar", export: "Exportar", render: "Render", update: "Actualizar",
    submit: "Enviar a revisión", utilities: "Utilidades", openFolder: "Abrir carpeta de trabajo",
    copyPath: "Copiar ruta de la carpeta de trabajo", sendToFarm: "Enviar a la granja…", savePreset: "Guardar como preset…",
    support: "Soporte…", panel: "OnCloud", details: "Detalles", browser: "Abrir en el Project Browser",
    noContext: "Aún no hay tarea: elige una con Cambiar contexto…", file: "Archivo", entity: "Entidad", task: "Tarea",
    project: "Proyecto", frames: "Fotogramas", status: "Estado", copied: "Ruta copiada",
    failed: "OnCloud no ha podido hacerlo: ",
    version: "Versión", follows: "sigue a", noVersion: "Primero Guardar archivo: el Run renderiza en la versión del archivo de trabajo.",
    noRender: "Añade «OnCloud · Render» (OnCloud › Exportar › Render) para renderizar en una versión.",
    publish: "1 · Publicar", review: "2 · Revisión", finalize: "3 · Finalizar", ready: "Lista", done: "Hecho",
    notDone: "Sin hacer", submitted: "Enviada", notSubmitted: "Sin enviar", nextRun: "Próximo Run",
    newPack: "pack nuevo", overwrite: "sobrescribir", overwriteWarning: "El Run renderiza sobre su contenido.",
    eachRun: "Crear un pack nuevo en cada Run", packs: "Packs de esta versión", noPacks: "Aún no hay packs: el Run renderiza el primero.",
    sameAs: "mismos ajustes que {pack}", firstPack: "primer pack", graphChanged: "grafo cambiado",
    modelsChanged: "modelos cambiados", inputsChanged: "entradas cambiadas", overwriteTitle: "¿Renderizar sobre su contenido?",
    overwriteQuestion: "La carpeta de {pack} ya existe. ¿Renderizar sobre su contenido?", runCancelled: "Run cancelado: no se ha renderizado nada.",
    runDone: "{pack} renderizado en {version} ({frames} fotogramas)", runFailed: "El Run no terminó; no se ha registrado nada.",
    runCancelledEngine: "El Run se canceló; no se ha registrado nada.", pack: "Pack", provenance: "Procedencia IA",
    kind: "Clase de pack", status: "Estado", rendered: "Renderizado", run: "Run", models: "Modelos", seed: "Semilla",
    params: "Parámetros", graph: "Grafo", inputs: "Entradas", aiClass: "Clase IA", workfile: "Archivo de trabajo",
    changes: "Qué ha cambiado", compare: "Comparar con", openGraph: "Abrir grafo", close: "Cerrar",
    colour: "Color", colourAlpha: "Color + alfa", depth: "Profundidad", alphaOnly: "Solo alfa", half: "Half", float: "Float",
    more: "Más", newDestination: "nuevo", overwrites: "sobrescribe", noDestination: "Primero Guardar archivo para ver dónde cae el Run",
    useSaveFile: "Usa Guardar archivo de OnCloud para una versión nueva",
  },
};
const t = (key, values) => Object.entries(values || {}).reduce((text, [name, value]) => text.replace("{" + name + "}", value),
  TEXT[LANG][key] || TEXT.en[key] || key);

async function oncloud(path, body) {
  const init = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  const response = await fetch("/oncloud/" + path, init);
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error((data && (data.detail?.message || data.detail || data.error?.message)) || response.status);
  return data;
}

const CONTENTS = { rgb: "colour", rgba: "colourAlpha", z: "depth", a: "alphaOnly" };
const PRECISION = { half: "half", float: "float" };
const COLORSPACES = ["ACEScg", "ACES2065-1", "ACEScct", "Linear Rec.709 (sRGB)", "Linear P3-D65", "Linear Rec.2020",
  "sRGB - Texture", "Raw"];
let colorspaces = { list: COLORSPACES, default: "ACEScg" };

async function loadColorspaces() {
  try {
    const data = await oncloud("colorspaces");
    const list = (Array.isArray(data?.colorspaces) ? data.colorspaces : []).map(String).filter(Boolean);
    if (list.length) colorspaces = { list, default: list.includes(data.default) ? data.default : list[0] };
  } catch (error) {
    colorspaces = { list: COLORSPACES, default: "ACEScg" };
  }
  for (const node of renderNodes()) decorateRender(node);
}

const colorspacesReady = loadColorspaces();

function toast(severity, detail) {
  app.extensionManager?.toast?.add({ severity, summary: "OnCloud", detail, life: 5000 });
}

const tool = (name) => () => oncloud("tool/" + name, {}).catch((error) => toast("error", t("failed") + error.message));

const COMMANDS = [
  ["oncloud.changeContext", "changeContext", tool("change_context")],
  ["oncloud.sceneBuilder", "sceneBuilder", tool("scene_builder")],
  ["oncloud.openFile", "openFile", tool("open_file")],
  ["oncloud.saveFile", "saveFile", tool("save_file")],
  ["oncloud.import", "import", tool("pack_browser")],
  ["oncloud.render", "render", () => addRender()],
  ["oncloud.update", "update", tool("updater")],
  ["oncloud.submit", "submit", tool("submit")],
  ["oncloud.openFolder", "openFolder", tool("open_folder")],
  ["oncloud.copyPath", "copyPath", () => copyPath()],
  ["oncloud.sendToFarm", "sendToFarm", tool("send_to_farm")],
  ["oncloud.savePreset", "savePreset", tool("save_preset")],
  ["oncloud.support", "support", tool("support")],
];

const MENU = [
  { path: ["OnCloud"], commands: ["oncloud.changeContext"] },
  { path: ["OnCloud"], commands: ["oncloud.sceneBuilder", "oncloud.openFile", "oncloud.saveFile"] },
  { path: ["OnCloud"], commands: ["oncloud.import"] },
  { path: ["OnCloud", t("export")], commands: ["oncloud.render"] },
  { path: ["OnCloud"], commands: ["oncloud.update"] },
  { path: ["OnCloud"], commands: ["oncloud.submit"] },
  { path: ["OnCloud", t("utilities")], commands: ["oncloud.openFolder", "oncloud.copyPath"] },
  { path: ["OnCloud"], commands: ["oncloud.sendToFarm", "oncloud.savePreset"] },
  { path: ["OnCloud"], commands: ["oncloud.support"] },
];

const workflows = () => app.extensionManager?.workflow;
const workflowPath = (name) => "workflows/" + name + ".json";
const isWorkflowTab = (wf) => Boolean(wf?.path?.startsWith("workflows/"));
const REFUSALS = ["save_file_first", "name_mismatch"];
let renaming = false;
let syncDepth = 0;
const restored = new WeakSet();
const RECOVERY = "oncloud.recovery.";

function recovery(name) {
  try {
    const text = localStorage.getItem(RECOVERY + name);
    return text ? JSON.parse(text) : null;
  } catch (error) {
    return null;
  }
}

function forgetRecovery(name) {
  try {
    localStorage.removeItem(RECOVERY + name);
  } catch (error) {}
}

function remember() {
  const wf = workflows()?.activeWorkflow;
  if (!wf?.oncloud) return;
  if (!wf.isModified || !wf.activeState) return forgetRecovery(wf.filename);
  try {
    localStorage.setItem(RECOVERY + wf.filename, JSON.stringify(wf.activeState));
  } catch (error) {}
}

function autosaving() {
  return app.extensionManager?.setting?.get?.("Comfy.Workflow.AutoSave") === "after delay";
}

function withCanvasSizes(state, canvas) {
  const sizes = new Map((canvas?.nodes || []).filter((node) => node.type === "OnCloudRender")
    .map((node) => [String(node.id), node.size]));
  if (!sizes.size || !Array.isArray(state?.nodes)) return state;
  return { ...state, nodes: state.nodes.map((node) => (node.type === "OnCloudRender" && sizes.has(String(node.id))
    ? { ...node, size: sizes.get(String(node.id)) } : node)) };
}

function markSaved(wf, state) {
  const text = JSON.stringify(withCanvasSizes(state, wf.activeState));
  wf.oncloudSize = text.length;
  wf.size = syncDepth ? -1 : text.length;
  wf.lastModified = Date.now();
  wf.content = wf.originalContent = text;
  wf.oncloud = true;
  wf.oncloudRefusal = null;
  if (!wf.oncloudHooked) {
    wf.oncloudHooked = true;
    const rename = wf.rename;
    wf.save = async function () {
      if (this.oncloudRefusal && autosaving()) throw new Error(this.oncloudRefusal);
      const result = await saveInPlace(this);
      if (!result.ok) throw new Error(result.message);
      return this;
    };
    wf.rename = async function (path) {
      if (renaming) return rename.call(this, path);
      toast("info", t("useSaveFile"));
      return this;
    };
    wf.delete = async function () {};
  }
  forgetRecovery(wf.filename);
  const tracker = wf.changeTracker;
  if (tracker) {
    tracker.initialState = JSON.parse(text);
    tracker.updateModified();
  }
}

function currentState(wf) {
  if (workflows()?.isActive(wf)) for (const node of renderNodes()) watchRender(node);
  wf.changeTracker?.prepareForSave?.();
  return wf.activeState ? JSON.parse(JSON.stringify(wf.activeState)) : null;
}

async function saveInPlace(wf) {
  const state = currentState(wf);
  if (!state) return { ok: false, message: t("failed") + wf.filename };
  let response;
  try {
    response = await fetch("/oncloud/workfile/save", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: wf.filename, workflow: state }) });
  } catch (error) {
    toast("error", t("failed") + error.message);
    return { ok: false, message: t("failed") + error.message };
  }
  if (response.ok) {
    markSaved(wf, state);
    return { ok: true };
  }
  const data = await response.json().catch(() => null);
  const code = data?.detail?.code || data?.code;
  const message = data?.detail?.message || data?.message || (typeof data?.detail === "string" && data.detail)
    || data?.error?.message || t("failed") + response.status;
  if (REFUSALS.includes(code)) wf.oncloudRefusal = message;
  if (code === "save_file_first" && workflows()?.isActive(wf)) await tool("save_file")();
  else toast("error", message);
  return { ok: false, message };
}

async function forget(store, wf) {
  if (wf.isModified) return false;
  wf.size = -1;
  if (!store.isActive(wf)) await store.closeWorkflow(wf);
  return true;
}

function wrapCommand(id, run) {
  const command = app.extensionManager?.command?.commands?.find((c) => c.id === id);
  if (!command || command.oncloudWrapped) return;
  const core = command.function;
  command.function = (metadata) => run(() => core(metadata));
  command.oncloudWrapped = true;
}

function wrapSaveCommands() {
  wrapCommand("Comfy.SaveWorkflow", async (core) => {
    const wf = workflows()?.activeWorkflow;
    if (!isWorkflowTab(wf)) return core();
    if (wf.oncloud) return void (await saveInPlace(wf));
    return tool("save_file")();
  });
  wrapCommand("Comfy.SaveWorkflowAs", (core) => (isWorkflowTab(workflows()?.activeWorkflow) ? tool("save_file")() : core()));
  wrapCommand("Comfy.RenameWorkflow", (core) => (workflows()?.activeWorkflow?.oncloud ? toast("info", t("useSaveFile")) : core()));
}

function holdOnCloudTabs(store, held) {
  for (const wf of store.workflows) if (wf.oncloud) wf.size = held ? -1 : wf.oncloudSize;
}

function watchStore() {
  const store = workflows();
  if (!store?.$onAction) return;
  store.$onAction(({ name, args, after, onError }) => {
    if (name === "closeWorkflow" && args[0]?.oncloud) {
      args[0].size = -1;
      forgetRecovery(args[0].filename);
    }
    if (name !== "syncWorkflows" && name !== "loadWorkflows") return;
    if (syncDepth++ === 0) holdOnCloudTabs(store, true);
    const release = () => {
      if (--syncDepth === 0) holdOnCloudTabs(store, false);
    };
    after(release);
    onError(release);
  });
}

async function tabsRestored() {
  const store = workflows();
  const until = Date.now() + 10000;
  while (store && !store.tabsRestored && Date.now() < until) await new Promise((resolve) => setTimeout(resolve, 100));
  for (const wf of store?.workflows || []) if (isWorkflowTab(wf) && !wf.oncloud) restored.add(wf);
}

async function adopt(store, wf, workflow) {
  if (!store.isActive(wf)) {
    const loaded = await wf.load();
    if ((await app.loadGraphData(loaded.activeState, true, true, wf)) === false) {
      return { loaded: false, name: wf.filename, reason: "failed" };
    }
  }
  restored.delete(wf);
  currentState(wf);
  markSaved(wf, workflow);
  return { loaded: true, name: wf.filename };
}

async function loadWorkfile(workflow, name) {
  const store = workflows();
  const existing = name && store?.getWorkflowByPath(workflowPath(name));
  if (existing && !existing.oncloud && restored.has(existing)) {
    if (!existing.isLoaded) await existing.load();
    if (existing.isTemporary || existing.isModified) return adopt(store, existing, workflow);
  }
  if (existing?.isModified) return { loaded: false, name, reason: "unsaved" };
  const backup = name ? recovery(name) : null;
  if (existing && !store.isOpen(existing) && !existing.isLoaded) {
    existing.size = -1;
    await store.closeWorkflow(existing);
  }
  const loaded = await app.loadGraphData(backup || workflow, true, true, name || null);
  if (loaded === false) return { loaded: false, name, reason: "failed" };
  if (!name) return { loaded: true };
  const wf = store?.activeWorkflow;
  const copy = existing && wf && wf !== existing && wf.filename.startsWith(name + " (");
  if (!wf || (wf.filename !== name && !copy)) return { loaded: false, name: wf?.filename, reason: "failed" };
  if (copy) {
    if (store.getWorkflowByPath(existing.path) === existing) {
      existing.size = -1;
      await store.closeWorkflow(existing);
    }
    renaming = true;
    try {
      await store.renameWorkflow(wf, workflowPath(name));
    } finally {
      renaming = false;
    }
  }
  const state = currentState(wf);
  if (!state) return { loaded: false, name: wf.filename, reason: "failed" };
  markSaved(wf, backup ? workflow : state);
  return { loaded: true, name };
}

function savedTarget(store, name, workflow) {
  const named = store.getWorkflowByPath(workflowPath(name));
  if (named?.oncloud) return named;
  const active = store.activeWorkflow;
  if (!isWorkflowTab(active) || (active.oncloud && active.filename !== name && !workflow)) return null;
  if (workflow) return active.activeState?.id && active.activeState.id === workflow.id ? active : null;
  return active.isTemporary && !active.oncloud ? active : null;
}

async function workfileSaved(name, workflow) {
  const store = workflows();
  const wf = name && store ? savedTarget(store, name, workflow) : null;
  if (!wf) return { saved: false };
  if (wf.filename !== name) {
    forgetRecovery(wf.filename);
    const other = store.getWorkflowByPath(workflowPath(name));
    if (other && other.path !== wf.path && !(await forget(store, other))) return { saved: false, name: wf.filename };
    wf.size = -1;
    renaming = true;
    try {
      await store.renameWorkflow(wf, workflowPath(name));
    } finally {
      renaming = false;
    }
  }
  const state = workflow || currentState(wf);
  if (state) markSaved(wf, state);
  return { saved: true, name: wf.filename };
}

function widenTabNames() {
  const style = document.createElement("style");
  style.textContent = ".workflow-tab .workflow-label{max-width:320px}";
  document.head.append(style);
}

let current = {};

async function copyPath() {
  const folder = current.work_folder || "";
  try {
    await navigator.clipboard.writeText(folder);
    toast("success", t("copied"));
  } catch (error) {
    toast("info", folder);
  }
}

function row(label, value) {
  const line = document.createElement("div");
  line.style.cssText = "display:flex;gap:8px;font-size:12px;line-height:20px";
  const name = document.createElement("span");
  name.textContent = label;
  name.style.cssText = "min-width:72px;opacity:.65";
  const text = document.createElement("span");
  text.textContent = value || "—";
  text.style.cssText = "overflow:hidden;text-overflow:ellipsis;white-space:nowrap";
  line.append(name, text);
  return line;
}

function button(label, run, primary) {
  const element = document.createElement("button");
  element.textContent = label;
  element.style.cssText = "padding:6px 12px;border-radius:14px;cursor:pointer;font:600 12px inherit;" + (primary
    ? "background:#36B7F0;border:1px solid #36B7F0;color:#08192B"
    : "background:transparent;border:1px solid #2C5478;color:#CDDDEC");
  element.onclick = run;
  return element;
}

function renderPanel(element) {
  element.innerHTML = "";
  element.style.cssText = "padding:16px;display:flex;flex-direction:column;gap:12px;color:#EAF2FB;background:#0E2438;height:100%";
  const header = document.createElement("div");
  header.style.cssText = "font:700 13px Montserrat, sans-serif";
  header.textContent = current.project ? [current.project, current.entity, current.task].filter(Boolean).join(" · ") : t("noContext");
  element.append(header);
  const details = document.createElement("div");
  details.append(row(t("file"), current.workfile), row(t("entity"), current.entity && current.frames
    ? current.entity + " · " + current.frames : current.entity), row(t("task"), current.task && current.task_status
    ? current.task + " · " + current.task_status : current.task), row(t("project"), current.project));
  element.append(details);
  const actions = document.createElement("div");
  actions.style.cssText = "display:flex;flex-wrap:wrap;gap:8px";
  actions.append(button(t("changeContext"), tool("change_context"), true), button(t("openFolder"), tool("open_folder")),
    button(t("copyPath"), copyPath));
  if (current.browser_url) actions.append(button(t("browser"), () => window.open(current.browser_url, "_blank")));
  element.append(actions);
  element.append(versionCard());
}

const AMBER = "#F2B24C";
const CARD = "border:1px solid #2C5478;border-radius:10px;padding:12px;display:flex;flex-direction:column;gap:8px";

function el(tag, css, text) {
  const node = document.createElement(tag);
  if (css) node.style.cssText = css;
  if (text !== undefined) node.textContent = text;
  return node;
}

function renderNodes() {
  return (app.graph?._nodes || []).filter((node) => node.type === "OnCloudRender");
}

function renderNode() {
  return renderNodes()[0];
}

function findWidget(node, name) {
  return node?.widgets?.find((w) => w.name === name);
}

function widgetValue(node, name) {
  return node?.widgets?.find((w) => w.name === name)?.value;
}

function renderInputs(node) {
  return { description: widgetValue(node, "description"), each_run: widgetValue(node, "each_run"),
    version: widgetValue(node, "version") };
}

function addRender() {
  const node = LiteGraph.createNode("OnCloudRender");
  const [x, y] = app.canvas?.graph_mouse || [400, 100];
  node.pos = [x, y];
  app.graph.add(node);
  app.graph.setDirtyCanvas(true, true);
  watchRender(node);
  refreshVersion();
}

function onChange(widget, flag, run) {
  if (!widget || widget[flag]) return;
  const previous = widget.callback;
  widget.callback = function (...args) {
    const answer = previous?.apply(this, args);
    run();
    return answer;
  };
  widget[flag] = true;
}

function watchRender(node) {
  for (const name of ["description", "each_run", "version"]) onChange(findWidget(node, name), "oncloudWatched", refreshSoon);
  decorateRender(node);
}

const label = (table, value) => (table[value] ? t(table[value]) : String(value ?? ""));

function decorateRender(node) {
  if (!node) return;
  const channels = findWidget(node, "channels");
  const precision = findWidget(node, "pixel_type");
  const space = findWidget(node, "colorspace");
  if (channels) channels.options.getOptionLabel = (value) => label(CONTENTS, value);
  if (precision) precision.options.getOptionLabel = (value) => label(PRECISION, value);
  onChange(channels, "oncloudDepth", () => {
    if (channels.value === "z" && precision && precision.value !== "float") {
      precision.value = "float";
      app.graph?.setDirtyCanvas(true, true);
    }
  });
  if (space?.type === "combo") {
    const list = colorspaces.list;
    space.options.values = !space.value || list.includes(space.value) ? [...list] : [space.value, ...list];
  }
  if (!node.oncloudDecorated) {
    node.oncloudDecorated = true;
    refit(node, () => {
      foldMore(node);
      addDestination(node);
    });
  }
}

function refit(node, change) {
  const auto = node.computeSize?.()[1];
  const height = node.size?.[1];
  const answer = change();
  const fit = node.computeSize?.()[1];
  if (auto !== undefined && fit !== undefined && height !== undefined) {
    const next = Math.abs(height - auto) < 1 ? fit : Math.max(node.size[1], fit);
    if (next !== node.size[1]) node.setSize([node.size[0], next]);
  }
  node.setDirtyCanvas?.(true, true);
  return answer;
}

function foldMore(node) {
  const more = ["description", "version"].map((name) => findWidget(node, name)).filter(Boolean);
  if (!more.length) return;
  for (const w of more) w.advanced = true;
  const layout = node.getLayoutWidgets;
  if (typeof layout !== "function") return;
  node.getLayoutWidgets = function (...args) {
    const widgets = layout.apply(this, args);
    if (LiteGraph.vueNodesMode || this.showAdvanced) return widgets;
    return widgets.filter((w) => !more.includes(w));
  };
  const toggle = node.toggleAdvanced;
  node.toggleAdvanced = function (...args) {
    return refit(this, () => toggle?.apply(this, args));
  };
}

function destination() {
  if (!plan) return t("noDestination");
  return [plan.pack, plan.mode === "overwrite" ? t("overwrites") : t("newDestination"), plan.version].filter(Boolean).join(" · ");
}

function addDestination(node) {
  if (!node.addCustomWidget || findWidget(node, "oncloud_destination")) return;
  let moreFrom = Infinity;
  node.addCustomWidget({
    name: "oncloud_destination",
    type: "oncloud_destination",
    value: "",
    serialize: false,
    options: { serialize: false },
    computeSize: (width) => [width, 26],
    draw(ctx, owner, width, y) {
      const more = t("more") + (owner.showAdvanced ? " \u25B4" : " \u25BE");
      ctx.save();
      ctx.font = "12px Inter, sans-serif";
      ctx.textBaseline = "middle";
      const moreWidth = ctx.measureText(more).width;
      ctx.fillStyle = plan?.mode === "overwrite" ? AMBER : "#9FC3E0";
      ctx.fillText(destination(), 15, y + 13, Math.max(0, width - moreWidth - 45));
      ctx.fillStyle = "#36B7F0";
      ctx.textAlign = "right";
      ctx.fillText(more, width - 15, y + 13);
      ctx.restore();
      moreFrom = width - 15 - moreWidth;
    },
    mouse(event, pos, owner) {
      if (!["pointerdown", "mousedown"].includes(event?.type) || pos[0] < moreFrom) return false;
      owner.toggleAdvanced?.();
      return true;
    },
  });
}

let plan = null;
let planError = "";
let pending = null;

function refreshSoon() {
  clearTimeout(pending);
  pending = setTimeout(refreshVersion, 300);
}

async function refreshVersion() {
  const node = renderNode();
  watchRender(node);
  if (!node) {
    plan = null;
    planError = t("noRender");
  } else {
    try {
      plan = await oncloud("run/plan", { render: renderInputs(node) });
      planError = "";
    } catch (error) {
      plan = null;
      planError = error.message;
    }
  }
  if (panel) renderPanel(panel);
  app.graph?.setDirtyCanvas(true, false);
}

function newestFirst(packs) {
  return [...packs].sort((a, b) => String(b.completed || b.name).localeCompare(String(a.completed || a.name)));
}

function changes(pack, previous) {
  if (!previous) return t("firstPack");
  const now = pack.ai || {}, before = previous.ai || {};
  const lines = [];
  if (now.seed !== before.seed) lines.push(t("seed") + " " + (before.seed ?? "—") + " → " + (now.seed ?? "—"));
  for (const key of new Set([...Object.keys(now.params || {}), ...Object.keys(before.params || {})])) {
    const a = (before.params || {})[key], b = (now.params || {})[key];
    if (JSON.stringify(a) !== JSON.stringify(b)) lines.push(key + " " + (a ?? "—") + " → " + (b ?? "—"));
  }
  if (JSON.stringify(now.models || []) !== JSON.stringify(before.models || [])) lines.push(t("modelsChanged"));
  if (JSON.stringify(now.inputs || []) !== JSON.stringify(before.inputs || [])) lines.push(t("inputsChanged"));
  if (now.graph_sha256 !== before.graph_sha256) lines.push(t("graphChanged"));
  return lines.length ? lines.join(" · ") : t("sameAs", { pack: previous.name });
}

function step(label, value, good) {
  const line = el("div", "display:flex;justify-content:space-between;font-size:12px;line-height:20px");
  line.append(el("span", "opacity:.65", label), el("span", "font-weight:600;color:" + (good ? "#7FD6A4" : "#CDDDEC"), value));
  return line;
}

function versionCard() {
  const card = el("div", CARD);
  card.append(el("div", "font:700 12px Montserrat, sans-serif;letter-spacing:.04em;text-transform:uppercase;opacity:.8",
    t("version")));
  if (!plan) {
    card.append(el("div", "font-size:12px;opacity:.8", planError || t("noVersion")));
    return card;
  }
  const name = el("div", "font:600 12px 'Roboto Mono', monospace;word-break:break-all", plan.version);
  card.append(name);
  if (plan.workfile) card.append(el("div", "font-size:11px;opacity:.65", t("follows") + " " + plan.workfile));
  const packs = plan.packs || [];
  card.append(step(t("publish"), plan.exists ? t("done") : t("ready"), plan.exists),
    step(t("review"), plan.submitted ? t("submitted") : t("notSubmitted"), Boolean(plan.submitted)),
    step(t("finalize"), plan.final ? t("done") : t("notDone"), Boolean(plan.final)));
  const next = el("div", "border-radius:8px;padding:8px;display:flex;flex-direction:column;gap:4px;background:" +
    (plan.mode === "overwrite" ? "rgba(242,178,76,.12);border:1px solid " + AMBER : "rgba(54,183,240,.08);border:1px solid #2C5478"));
  next.append(el("div", "font-size:11px;opacity:.65", t("nextRun")));
  next.append(el("div", "font:600 12px 'Roboto Mono', monospace" + (plan.mode === "overwrite" ? ";color:" + AMBER : ""),
    plan.pack + " · " + (plan.mode === "overwrite" ? t("overwrite") : t("newPack"))));
  if (plan.mode === "overwrite") next.append(el("div", "font-size:11px;color:" + AMBER, t("overwriteWarning")));
  const toggle = el("label", "display:flex;gap:6px;align-items:center;font-size:12px;cursor:pointer");
  const box = el("input");
  box.type = "checkbox";
  box.checked = plan.each_run !== "overwrite";
  box.onchange = () => {
    const node = renderNode();
    const widget = node?.widgets?.find((w) => w.name === "each_run");
    if (widget) {
      widget.value = box.checked ? "new pack" : "overwrite";
      app.graph.setDirtyCanvas(true, true);
    }
    refreshVersion();
  };
  toggle.append(box, el("span", "", t("eachRun")));
  next.append(toggle);
  card.append(next);
  card.append(el("div", "font-size:11px;opacity:.65;margin-top:4px", t("packs")));
  const ordered = newestFirst(packs.filter((p) => p.ai));
  if (!ordered.length) card.append(el("div", "font-size:12px;opacity:.8", t("noPacks")));
  const oldestFirst = [...ordered].reverse();
  for (const pack of ordered) {
    const previous = oldestFirst[oldestFirst.indexOf(pack) - 1];
    const line = el("button", "all:unset;cursor:pointer;display:flex;flex-direction:column;gap:2px;padding:6px 8px;" +
      "border-radius:6px;border:1px solid transparent");
    line.onmouseenter = () => { line.style.borderColor = "#2C5478"; };
    line.onmouseleave = () => { line.style.borderColor = "transparent"; };
    line.append(el("span", "font:600 12px 'Roboto Mono', monospace", pack.name + (pack.status ? " · " + pack.status : "")),
      el("span", "font-size:11px;opacity:.7", changes(pack, previous)));
    line.onclick = () => packWindow(pack, ordered);
    card.append(line);
  }
  return card;
}

function group(title, rows) {
  const box = el("div", CARD);
  box.append(el("div", "font:700 12px Montserrat, sans-serif", title));
  for (const [label, value] of rows) box.append(row(label, value));
  return box;
}

function packWindow(pack, packs) {
  const shade = el("div", "position:fixed;inset:0;background:rgba(4,12,22,.6);z-index:10000;display:flex;" +
    "align-items:center;justify-content:center");
  const box = el("div", "width:min(760px,92vw);max-height:86vh;overflow:auto;background:#0E2438;color:#EAF2FB;" +
    "border:1px solid #2C5478;border-radius:14px;padding:20px;display:flex;flex-direction:column;gap:12px");
  shade.append(box);
  shade.onclick = (event) => { if (event.target === shade) shade.remove(); };
  box.append(el("div", "font:700 14px Montserrat, sans-serif", pack.name + " · " + plan.version));
  const ai = pack.ai || {};
  const range = pack.frame_range ? pack.frame_range.start + "–" + pack.frame_range.end : "";
  box.append(group(t("pack"), [[t("pack"), pack.name], [t("kind"), "ComfyUIRenderPack"], [t("status"), pack.status],
    [t("frames"), range], [t("rendered"), pack.completed]]));
  box.append(group(t("provenance"), [[t("run"), ai.job_id], [t("models"), (ai.models || []).map((m) => m.name + " " +
    String(m.sha256 || "").slice(0, 12)).join(", ")], [t("seed"), ai.seed], [t("params"), JSON.stringify(ai.params || {})],
    [t("graph"), String(ai.graph_sha256 || "").slice(0, 16)], [t("inputs"), (ai.inputs || []).join(", ")],
    [t("aiClass"), ai.class], [t("workfile"), ai.workfile]]));
  const others = packs.filter((p) => p !== pack);
  const compareLine = el("div", "display:flex;gap:8px;align-items:center;font-size:12px");
  const select = el("select", "background:#08192B;color:#EAF2FB;border:1px solid #2C5478;border-radius:6px;padding:4px");
  for (const other of others) {
    const option = el("option", "", other.name);
    option.value = other.name;
    select.append(option);
  }
  const index = packs.indexOf(pack);
  if (packs[index + 1]) select.value = packs[index + 1].name;
  const diff = el("div", "font-size:12px;opacity:.85");
  const showDiff = () => {
    const other = others.find((p) => p.name === select.value);
    diff.textContent = other ? t("changes") + ": " + changes(pack, other) : "";
  };
  select.onchange = showDiff;
  compareLine.append(el("span", "opacity:.65", t("compare")), select);
  if (others.length) box.append(compareLine, diff);
  showDiff();
  const actions = el("div", "display:flex;gap:8px;justify-content:flex-end");
  if (ai.workfile) {
    actions.append(button(t("openGraph"), () => oncloud("workfile/open", { name: ai.workfile })
      .then(() => shade.remove()).catch((error) => toast("error", t("failed") + error.message))));
  }
  actions.append(button(t("close"), () => shade.remove(), true));
  box.append(actions);
  document.body.append(shade);
}

async function confirmOverwrite(pack) {
  const dialog = app.extensionManager?.dialog;
  if (dialog?.confirm) {
    return Boolean(await dialog.confirm({ title: t("overwriteTitle"), message: t("overwriteQuestion", { pack }),
      type: "overwrite" }));
  }
  return window.confirm(t("overwriteQuestion", { pack }));
}

async function beforeRun() {
  const node = renderNode();
  if (!node) return;
  const next = await oncloud("run/plan", { render: renderInputs(node) });
  if (!next.exists) return;
  if (!(await confirmOverwrite(next.pack))) throw new Error(t("runCancelled"));
  await oncloud("run/confirm", { targets: [next.target] });
}

function guardRuns() {
  const queue = api.queuePrompt.bind(api);
  api.queuePrompt = async (...args) => {
    await beforeRun();
    return queue(...args);
  };
}

let panel = null;

async function refresh() {
  try {
    current = await oncloud("context");
  } catch (error) {
    current = {};
  }
  await refreshVersion();
}

function loadVersionNodes() {
  return app.graph._nodes.filter((node) => node.type === "OnCloudLoadVersion").map((node) => ({
    id: node.id,
    version: widgetValue(node, "version"),
    pack: widgetValue(node, "pack"),
    directory: widgetValue(node, "directory"),
    source: widgetValue(node, "source"),
  }));
}

function setWidget(node, name, value) {
  const widget = node.widgets?.find((w) => w.name === name);
  if (widget) widget.value = value;
}

const HANDLERS = {
  "graph.get": async () => ({ workflow: app.graph.serialize() }),
  "graph.prompt": async () => ({ prompt: (await app.graphToPrompt()).output }),
  "graph.load": async ({ workflow, name }) => loadWorkfile(workflow, name),
  "workflow.saved": async ({ name, workflow }) => workfileSaved(name, workflow),
  "nodes.load_versions": async () => ({ nodes: loadVersionNodes() }),
  "node.add_load_version": async ({ version, pack, directory, source, start, count }) => {
    const node = LiteGraph.createNode("OnCloudLoadVersion");
    for (const [name, value] of Object.entries({ version, pack, directory, source, start, count })) {
      if (value !== undefined) setWidget(node, name, value);
    }
    const [x, y] = app.canvas?.graph_mouse || [100, 100];
    node.pos = [x, y];
    app.graph.add(node);
    app.graph.setDirtyCanvas(true, true);
    return { id: node.id };
  },
  "node.set_version": async ({ id, version, pack, directory, source }) => {
    const node = app.graph.getNodeById(id);
    if (!node) throw new Error("no node " + id);
    for (const [name, value] of Object.entries({ version, pack, directory, source })) {
      if (value !== undefined) setWidget(node, name, value);
    }
    app.graph.setDirtyCanvas(true, true);
    return { id };
  },
  "node.focus": async ({ id }) => {
    const node = app.graph.getNodeById(Number(id)) || app.graph.getNodeById(id);
    if (!node) throw new Error("no node " + id);
    app.canvas.selectNode(node);
    if (app.canvas.centerOnNode) app.canvas.centerOnNode(node);
    app.graph.setDirtyCanvas(true, true);
    return { id };
  },
  "context.changed": async () => {
    await refresh();
    return {};
  },
  "run.finished": async ({ version, pack, frames }) => {
    toast("success", t("runDone", { version, pack, frames }));
    await refreshVersion();
    return {};
  },
  "run.ended": async ({ outcome, message }) => {
    toast(outcome === "cancelled" ? "info" : "error", outcome === "cancelled" ? t("runCancelledEngine")
      : t("runFailed") + (message ? " " + message : ""));
    await refreshVersion();
    return {};
  },
  "toast": async ({ severity, message }) => {
    toast(severity || "info", message);
    return {};
  },
};

async function serve() {
  await tabsRestored();
  for (;;) {
    let commands = [];
    try {
      commands = (await oncloud("events")) || [];
    } catch (error) {
      await new Promise((resolve) => setTimeout(resolve, 3000));
      continue;
    }
    for (const command of commands) {
      const handler = HANDLERS[command.op];
      let reply;
      try {
        reply = { id: command.id, result: handler ? await handler(command.params || {}) : null,
          error: handler ? null : "unknown op " + command.op };
      } catch (error) {
        reply = { id: command.id, result: null, error: String(error.message || error) };
      }
      await oncloud("results", reply).catch(() => {});
    }
  }
}

app.registerExtension({
  name: "OnCloud.Workstation",
  commands: COMMANDS.map(([id, key, run]) => ({ id, label: t(key), function: run })),
  menuCommands: MENU,
  async beforeRegisterNodeDef(nodeType, nodeData) {
    const optional = nodeData?.name === "OnCloudRender" ? nodeData.input?.optional : null;
    if (!optional?.colorspace) return;
    await Promise.race([colorspacesReady, new Promise((resolve) => setTimeout(resolve, 1500))]);
    optional.colorspace = [[...colorspaces.list], { ...(optional.colorspace[1] || {}), default: colorspaces.default }];
  },
  async setup() {
    app.extensionManager.registerSidebarTab({
      id: "oncloud",
      icon: "pi pi-cloud",
      title: t("panel"),
      tooltip: t("panel"),
      type: "custom",
      render: (element) => {
        panel = element;
        renderPanel(element);
        refreshSoon();
      },
    });
    guardRuns();
    wrapSaveCommands();
    watchStore();
    api.addEventListener("graphChanged", remember);
    widenTabNames();
    await refresh();
    serve();
  },
  async refreshComboInNodes() {
    for (const node of renderNodes()) decorateRender(node);
  },
  async afterConfigureGraph() {
    await refreshVersion();
  },
  nodeCreated(node) {
    if (node.type === "OnCloudRender" || node.comfyClass === "OnCloudRender") {
      setTimeout(() => watchRender(node), 0);
      refreshSoon();
    }
  },
});
