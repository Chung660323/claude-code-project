// Obsidian 的替身：只提供外掛用到的部分
class Notice { constructor(msg) { (window.__notices = window.__notices || []).push(msg); } }
class Plugin {
  constructor(app) { this.app = app; this._data = null; }
  registerEditorExtension(ext) { this.app._exts.push(ext); }
  addRibbonIcon(icon, title, cb) { this.app._ribbon.push({ icon, title, cb }); return document.createElement('div'); }
  addCommand(c) { this.app._commands.push(c); return c; }
  async loadData() { return this._data; }
  async saveData(d) { this._data = JSON.parse(JSON.stringify(d)); }
}
module.exports = { Plugin, Notice };
