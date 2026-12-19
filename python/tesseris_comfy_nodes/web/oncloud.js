import { app } from "../../scripts/app.js";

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
  },
};
const t = (key) => TEXT[LANG][key] || TEXT.en[key] || key;

async function oncloud(path, body) {
  const init = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  const response = await fetch("/oncloud/" + path, init);
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error((data && (data.detail?.message || data.detail || data.error?.message)) || response.status);
  return data;
}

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
  ["oncloud.render", "render", () => app.queuePrompt(0)],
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
}

let panel = null;

async function refresh() {
  try {
    current = await oncloud("context");
  } catch (error) {
    current = {};
  }
  if (panel) renderPanel(panel);
}

function loadVersionNodes() {
  return app.graph._nodes.filter((node) => node.type === "OnCloudLoadVersion").map((node) => ({
    id: node.id,
    version: node.widgets?.find((w) => w.name === "version")?.value,
    pack: node.widgets?.find((w) => w.name === "pack")?.value,
    directory: node.widgets?.find((w) => w.name === "directory")?.value,
  }));
}

function setWidget(node, name, value) {
  const widget = node.widgets?.find((w) => w.name === name);
  if (widget) widget.value = value;
}

const HANDLERS = {
  "graph.get": async () => ({ workflow: app.graph.serialize() }),
  "graph.prompt": async () => ({ prompt: (await app.graphToPrompt()).output }),
  "graph.load": async ({ workflow }) => {
    await app.loadGraphData(workflow);
    return { loaded: true };
  },
  "nodes.load_versions": async () => ({ nodes: loadVersionNodes() }),
  "node.add_load_version": async ({ version, pack, directory, start, count }) => {
    const node = LiteGraph.createNode("OnCloudLoadVersion");
    for (const [name, value] of Object.entries({ version, pack, directory, start, count })) {
      if (value !== undefined) setWidget(node, name, value);
    }
    const [x, y] = app.canvas?.graph_mouse || [100, 100];
    node.pos = [x, y];
    app.graph.add(node);
    app.graph.setDirtyCanvas(true, true);
    return { id: node.id };
  },
  "node.set_version": async ({ id, version, pack, directory }) => {
    const node = app.graph.getNodeById(id);
    if (!node) throw new Error("no node " + id);
    for (const [name, value] of Object.entries({ version, pack, directory })) {
      if (value !== undefined) setWidget(node, name, value);
    }
    app.graph.setDirtyCanvas(true, true);
    return { id };
  },
  "context.changed": async () => {
    await refresh();
    return {};
  },
  "toast": async ({ severity, message }) => {
    toast(severity || "info", message);
    return {};
  },
};

async function serve() {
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
      },
    });
    await refresh();
    serve();
  },
});
