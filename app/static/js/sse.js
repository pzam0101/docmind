(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) {
    module.exports = api;
  } else {
    root.DocMindSSE = api;
  }
})(globalThis, function () {
  class Parser {
    constructor() {
      this.decoder = new TextDecoder();
      this.buffer = "";
    }

    push(bytes, final = false) {
      if (bytes) {
        this.buffer += this.decoder.decode(bytes, { stream: !final });
      }
      if (final) {
        this.buffer += this.decoder.decode();
      }

      const events = [];
      let boundary;
      while ((boundary = /(?:\r\n|\r|\n){2}/.exec(this.buffer))) {
        events.push(...this.parseFrame(this.buffer.slice(0, boundary.index)));
        this.buffer = this.buffer.slice(boundary.index + boundary[0].length);
      }
      if (final && this.buffer.trim()) {
        events.push(...this.parseFrame(this.buffer));
        this.buffer = "";
      }
      return events;
    }

    parseFrame(frame) {
      const payload = frame
        .split(/\r\n|\r|\n/)
        .filter((line) => line.startsWith("data:"))
        .map((line) => line.slice(5).replace(/^ /, ""))
        .join("\n");
      return payload ? [JSON.parse(payload)] : [];
    }
  }

  function appendToken(current, token) {
    if (typeof token !== "string") {
      throw new TypeError("Stream token must be text.");
    }
    return current + token;
  }

  return { Parser, appendToken };
});
