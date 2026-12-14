// Keep automated game sessions from confining the desktop cursor, even in headless Edge.
(() => {
    Object.defineProperty(Element.prototype, "requestPointerLock", {
        configurable: true,
        writable: true,
        value() {
            return Promise.reject(new DOMException("Pointer lock disabled during automation", "NotAllowedError"));
        }
    });
})();
