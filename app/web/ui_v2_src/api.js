/* Ayabot WebUI v2 · API 封装
 * 归属：lead。其他人不要改这个文件；需要新接口请发消息。
 * 约定：全部请求带 credentials:'include'（走现有 cookie 会话）；
 *       401 抛 {code:401}，由 shell 切到登录态；其它错误抛 Error(message)。
 */
(function () {
  'use strict';
  var AYA = (window.AYA = window.AYA || {});

  function qs(o) {
    var p = [];
    for (var k in o) {
      if (!o.hasOwnProperty(k)) continue;
      var v = o[k];
      if (v === undefined || v === null || v === '') continue;
      p.push(encodeURIComponent(k) + '=' + encodeURIComponent(v));
    }
    return p.length ? '?' + p.join('&') : '';
  }

  function err(message, code) {
    var e = new Error(message || '请求失败');
    if (code) e.code = code;
    return e;
  }

  function request(method, url, body) {
    var init = { method: method, credentials: 'include', headers: {} };
    if (body instanceof FormData) {
      init.body = body;
    } else if (body !== undefined) {
      init.headers['Content-Type'] = 'application/json';
      init.body = JSON.stringify(body);
    }
    return fetch(url, init).then(function (res) {
      if (res.status === 401) throw err('登录已过期，请重新登录', 401);
      var ct = res.headers.get('content-type') || '';
      var parse = ct.indexOf('application/json') >= 0 ? res.json() : res.text();
      return parse.then(function (data) {
        if (!res.ok) {
          var msg = data && data.error ? data.error : 'HTTP ' + res.status;
          throw err(msg, res.status);
        }
        return data;
      }, function () {
        throw err('响应解析失败（HTTP ' + res.status + '）', res.status);
      });
    }, function () {
      throw err('网络不可达，请确认 WebUI 服务还在运行');
    });
  }

  AYA.api = {
    qs: qs,
    get: function (url, params) { return request('GET', url + qs(params || {})); },
    post: function (url, body) { return request('POST', url, body === undefined ? {} : body); },
    put: function (url, body) { return request('PUT', url, body === undefined ? {} : body); },
    del: function (url, body) { return request('DELETE', url, body); },
    upload: function (url, formData) { return request('POST', url, formData); },
    /** 下载类接口（导出、备份）：直接触发浏览器保存 */
    download: function (url, filename) {
      return fetch(url, { credentials: 'include' }).then(function (r) {
        if (!r.ok) throw err('导出失败 HTTP ' + r.status, r.status);
        return r.blob();
      }).then(function (blob) {
        var a = document.createElement('a');
        var obj = URL.createObjectURL(blob);
        a.href = obj;
        a.download = filename || 'download';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        setTimeout(function () { URL.revokeObjectURL(obj); }, 4000);
      });
    }
  };
})();
