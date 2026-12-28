'use strict';
// 打字機模式：打字或用方向鍵移動時，讓游標所在的那一行停在編輯畫面的中間。
// 只改編輯畫面的捲動位置，不改筆記內容，也不連網路。

const { Plugin, Notice } = require('obsidian');
const { EditorView, ViewPlugin } = require('@codemirror/view');

const BODY_CLASS = 'my-typewriter-mode';
const DEFAULT_SETTINGS = { enabled: true };
// 按鍵後這段時間內的游標移動，當成鍵盤造成的（給 Vim 模式這類不標記來源的移動用）
const KEY_WINDOW_MS = 400;
// 差距小於這個像素就不捲，避免一兩個像素的來回抖動
const MIN_SHIFT_PX = 3;

function centerExtension() {
  return ViewPlugin.fromClass(class {
    constructor(view) {
      this.view = view;
      this.lastKeyAt = 0;
      this.pending = false;
      this.onKeyDown = () => { this.lastKeyAt = Date.now(); };
      this.onPointerDown = () => { this.lastKeyAt = 0; };
      // 輸入法組字結束（含語音輸入）時置中一次
      this.onCompositionEnd = () => this.schedule();
      view.contentDOM.addEventListener('keydown', this.onKeyDown, true);
      view.contentDOM.addEventListener('pointerdown', this.onPointerDown, true);
      view.contentDOM.addEventListener('compositionend', this.onCompositionEnd);
    }

    update(update) {
      if (!update.docChanged && !update.selectionSet) return;
      // 組字中不捲動，免得選字視窗跟著跳；組完再一次置中
      if (update.view.composing) return;
      let fromUser = false;
      for (const tr of update.transactions) {
        // 用滑鼠或手指點的，不觸發
        if (tr.isUserEvent('select.pointer')) return;
        if (tr.isUserEvent('input') || tr.isUserEvent('delete') || tr.isUserEvent('undo') ||
            tr.isUserEvent('redo') || tr.isUserEvent('select')) {
          fromUser = true;
        }
      }
      if (!fromUser && update.selectionSet && Date.now() - this.lastKeyAt < KEY_WINDOW_MS) {
        fromUser = true;
      }
      if (fromUser) this.schedule();
    }

    // 等編輯器把畫面排好，再讀游標位置、調整捲動；同一畫格內多次要求只做一次
    schedule() {
      if (this.pending) return;
      this.pending = true;
      this.view.requestMeasure({
        read: (view) => {
          const head = view.state.selection.main.head;
          const caret = view.coordsAtPos(head, 1) || view.coordsAtPos(head, -1);
          if (!caret) return null;
          const box = view.scrollDOM.getBoundingClientRect();
          const middle = box.top + view.scrollDOM.clientHeight / 2;
          return (caret.top + caret.bottom) / 2 - middle;
        },
        write: (shift, view) => {
          this.pending = false;
          if (shift === null) {
            // 游標不在目前畫面上（例如一下跳到文件尾）：交給編輯器自己置中
            const head = view.state.selection.main.head;
            setTimeout(() => {
              if (!view.composing) {
                view.dispatch({ effects: EditorView.scrollIntoView(head, { y: 'center' }) });
              }
            }, 0);
            return;
          }
          if (Math.abs(shift) >= MIN_SHIFT_PX) view.scrollDOM.scrollTop += shift;
        },
      });
    }

    destroy() {
      this.view.contentDOM.removeEventListener('keydown', this.onKeyDown, true);
      this.view.contentDOM.removeEventListener('pointerdown', this.onPointerDown, true);
      this.view.contentDOM.removeEventListener('compositionend', this.onCompositionEnd);
    }
  });
}

module.exports = class TypewriterModePlugin extends Plugin {
  async onload() {
    this.settings = Object.assign({}, DEFAULT_SETTINGS, await this.loadData());
    this.editorExtensions = [];
    this.registerEditorExtension(this.editorExtensions);
    this.apply();

    this.addRibbonIcon('keyboard', '切換打字機模式', () => this.toggle());
    this.addCommand({
      id: 'toggle-typewriter-mode',
      name: '切換打字機模式',
      callback: () => this.toggle(),
    });
  }

  onunload() {
    document.body.classList.remove(BODY_CLASS);
  }

  async toggle() {
    this.settings.enabled = !this.settings.enabled;
    this.apply();
    await this.saveData(this.settings);
    new Notice(this.settings.enabled ? '打字機模式：開' : '打字機模式：關');
  }

  apply() {
    this.editorExtensions.length = 0;
    if (this.settings.enabled) this.editorExtensions.push(centerExtension());
    document.body.classList.toggle(BODY_CLASS, this.settings.enabled);
    this.app.workspace.updateOptions();
  }
};
