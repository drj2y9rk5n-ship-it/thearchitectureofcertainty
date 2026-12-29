/* The Architecture of Certainty: a small page runtime.
   Each page ships its markup as a tree (window.DC_TREE) and a Component class.
   renderVals() returns the values the markup binds to; setState() re-renders.
   Supports {{ path }} bindings, <sc-if value>, <sc-for list as>, onClick, onChange (input) and onSubmit. */
(function () {
  'use strict';
  var EVENTS = { onclick: 'click', onchange: 'input', onsubmit: 'submit' };
  var BIND = /\{\{\s*([^}]+?)\s*\}\}/g;

  function DCLogic(props) { this.props = props || {}; this.state = {}; }
  DCLogic.prototype.setState = function (patch) {
    var next = typeof patch === 'function' ? patch(this.state, this.props) : patch;
    for (var k in next) if (Object.prototype.hasOwnProperty.call(next, k)) this.state[k] = next[k];
    if (this.__render) this.__render();
  };
  window.DCLogic = DCLogic;

  function lookup(path, scopes) {
    if (path === 'true') return true;
    if (path === 'false') return false;
    if (path === 'null') return null;
    if (/^-?\d+(\.\d+)?$/.test(path)) return Number(path);
    var parts = path.split('.');
    for (var i = scopes.length - 1; i >= 0; i--) {
      var s = scopes[i];
      if (s != null && Object.prototype.hasOwnProperty.call(s, parts[0])) {
        var v = s[parts[0]];
        for (var j = 1; j < parts.length && v != null; j++) v = v[parts[j]];
        return v;
      }
    }
    return undefined;
  }
  function single(str, scopes) {
    var m = /^\s*\{\{\s*([^}]+?)\s*\}\}\s*$/.exec(str);
    return m ? lookup(m[1], scopes) : str;
  }
  function interp(str, scopes) {
    if (str.indexOf('{{') < 0) return str;
    return str.replace(BIND, function (_, p) { var v = lookup(p, scopes); return v == null ? '' : String(v); });
  }

  function build(nodes, scopes, out) {
    for (var i = 0; i < nodes.length; i++) {
      var n = nodes[i];
      if (typeof n === 'string') { out.push(document.createTextNode(interp(n, scopes))); continue; }
      var tag = n[0], attrs = n[1], kids = n[2];
      if (tag === 'sc-if') {
        if (single(attrs.value || '', scopes)) build(kids, scopes, out);
        continue;
      }
      if (tag === 'sc-for') {
        var list = single(attrs.list || '', scopes) || [];
        var as = attrs.as || 'item';
        for (var k = 0; k < list.length; k++) {
          var sc = {}; sc[as] = list[k];
          build(kids, scopes.concat([sc]), out);
        }
        continue;
      }
      var el = document.createElement(tag);
      var h = null;
      for (var a in attrs) {
        if (a.indexOf('hint-') === 0) continue;
        if (EVENTS[a]) { var fn = single(attrs[a], scopes); if (typeof fn === 'function') { h = h || {}; h[EVENTS[a]] = fn; } continue; }
        el.setAttribute(a, interp(attrs[a], scopes));
      }
      if (h) el.__h = h;
      var inner = [];
      build(kids, scopes, inner);
      for (var c = 0; c < inner.length; c++) el.appendChild(inner[c]);
      out.push(el);
    }
  }

  function syncAttrs(x, y) {
    var i, a;
    for (i = x.attributes.length - 1; i >= 0; i--) { a = x.attributes[i].name; if (!y.hasAttribute(a)) x.removeAttribute(a); }
    for (i = 0; i < y.attributes.length; i++) { a = y.attributes[i]; if (x.getAttribute(a.name) !== a.value) x.setAttribute(a.name, a.value); }
    x.__h = y.__h;
    if ((x.tagName === 'INPUT' || x.tagName === 'TEXTAREA') && y.hasAttribute('value')) {
      var v = y.getAttribute('value');
      if (x.value !== v) x.value = v;
    }
  }
  function morph(a, fresh) {
    var i;
    for (i = 0; i < fresh.length; i++) {
      var x = a.childNodes[i], y = fresh[i];
      if (!x) { a.appendChild(y); continue; }
      if (x.nodeType !== y.nodeType || x.nodeName !== y.nodeName) { a.replaceChild(y, x); continue; }
      if (x.nodeType === 3) { if (x.data !== y.data) x.data = y.data; continue; }
      syncAttrs(x, y);
      morph(x, Array.prototype.slice.call(y.childNodes));
    }
    while (a.childNodes.length > fresh.length) a.removeChild(a.lastChild);
  }

  window.DC = {
    mount: function (Component, props) {
      var root = document.getElementById('dc-root');
      var comp = new Component(props || {});
      function render() {
        var out = [];
        build(window.DC_TREE, [comp.renderVals()], out);
        morph(root, out);
      }
      comp.__render = render;
      ['click', 'input', 'submit'].forEach(function (type) {
        root.addEventListener(type, function (ev) {
          for (var el = ev.target; el && el !== root.parentNode; el = el.parentNode) {
            if (el.__h && el.__h[type]) { el.__h[type](ev); return; }
          }
        });
      });
      render();
      if (comp.componentDidMount) comp.componentDidMount();
      window.addEventListener('pagehide', function () { if (comp.componentWillUnmount) comp.componentWillUnmount(); });
    }
  };
})();
