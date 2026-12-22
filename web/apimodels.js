// ComfyUI-APIMODELS frontend: the API key setting (Settings -> APIMODELS) and a read-only text box that shows
// each node's result line (cost, balance left, or the balance / quota report).
import { app } from "../../scripts/app.js";

const TEXT_WIDGET = "apimodels_result";

function showText(node, text) {
  let w = node.widgets?.find((x) => x.name === TEXT_WIDGET);
  if (!w) {
    w = node.addWidget("text", TEXT_WIDGET, "", () => {}, { serialize: false });
    // multiline read-only look where the frontend supports it
    if (w.inputEl) { w.inputEl.readOnly = true; w.inputEl.style.opacity = 0.8; }
    w.serializeValue = () => undefined;
  }
  w.value = text;
  if (w.inputEl) w.inputEl.value = text;
  node.setDirtyCanvas(true, true);
}

app.registerExtension({
  name: "APIMODELS.Nodes",
  settings: [
    {
      id: "APIMODELS.ApiKey",
      category: ["APIMODELS", "Account", "API key"],
      name: "APIMODELS API key (sk_...)",
      tooltip: "Create one at apimodels.app/console/api-keys. Stored in your ComfyUI user settings on this machine, never in workflows you share.",
      type: "text",
      defaultValue: "",
    },
  ],
  async beforeRegisterNodeDef(nodeType, nodeData) {
    if (!nodeData?.name?.startsWith("APIMODELS")) return;
    const onExecuted = nodeType.prototype.onExecuted;
    nodeType.prototype.onExecuted = function (message) {
      onExecuted?.apply(this, arguments);
      const t = message?.apimodels_text;
      if (t && t.length) showText(this, Array.isArray(t) ? t.join("\n") : String(t));
    };
  },
});
