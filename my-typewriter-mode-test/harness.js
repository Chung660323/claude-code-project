const { EditorView, keymap, drawSelection } = require('@codemirror/view');
const { EditorState, Compartment } = require('@codemirror/state');
const { defaultKeymap, history, historyKeymap } = require('@codemirror/commands');
const TypewriterModePlugin = require('../my-typewriter-mode/main.js');

const comp = new Compartment();
const app = { _exts: [], _ribbon: [], _commands: [], workspace: { updateOptions() { if (window.__view) window.__view.dispatch({ effects: comp.reconfigure(app._exts.flat()) }); } } };
const lines = [];
for (let i = 1; i <= 200; i++) lines.push(`第 ${i} 行　這是測試用的段落文字，用來檢查打字機模式的捲動行為。`);
(async () => {
  const plugin = new TypewriterModePlugin(app, {});
  await plugin.onload();
  const host = document.querySelector('.cm-host');
  const view = new EditorView({
    parent: host,
    state: EditorState.create({ doc: lines.join('\n'), extensions: [history(), drawSelection(), EditorView.lineWrapping, keymap.of([...defaultKeymap, ...historyKeymap]), comp.of(app._exts.flat())] }),
  });
  window.__view = view;
  window.__tw = {
    view, plugin, app,
    caretOffset() {
      const c = view.coordsAtPos(view.state.selection.main.head, 1) || view.coordsAtPos(view.state.selection.main.head, -1);
      if (!c) return null;
      const r = view.scrollDOM.getBoundingClientRect();
      return Math.round((c.top + c.bottom) / 2 - (r.top + view.scrollDOM.clientHeight / 2));
    },
    line() { return view.state.doc.lineAt(view.state.selection.main.head).number; },
    scrollTop() { return Math.round(view.scrollDOM.scrollTop); },
    lineHeight() { return Math.round(view.defaultLineHeight); },
    padBottom() { return getComputedStyle(view.contentDOM).paddingBottom; },
  };
  window.__ready = true;
})();
