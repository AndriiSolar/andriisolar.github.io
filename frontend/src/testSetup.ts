import "@testing-library/jest-dom/vitest";

// JSDOM-Polyfill für natives HTMLDialogElement.showModal / close in Unit-Tests
if (typeof HTMLDialogElement !== "undefined") {
  if (!HTMLDialogElement.prototype.showModal) {
    HTMLDialogElement.prototype.showModal = function showModalPolyfill() {
      this.setAttribute("open", "");
    };
  }
  if (!HTMLDialogElement.prototype.close) {
    HTMLDialogElement.prototype.close = function closePolyfill() {
      this.removeAttribute("open");
    };
  }
}
