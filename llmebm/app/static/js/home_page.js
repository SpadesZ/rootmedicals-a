/*
 * 模組定位: llmebm 首頁科別總表與科別樹（Round 3 Fix-3 v0.1，從 index.html 的 inline script 移出，CSP script-src 'self'）。
 * 主要責任:
 *   1. 載入科別總表；每個科別是真的 <button>（鍵盤可操作），不是沒有 href 的 <a>。
 *   2. 科別樹：群組是 <button aria-expanded>，主題是真的 <a href="/topic/...">；麵包屑用 DOM 建立。
 *   3. 載入中／沒有資料／錯誤（含「再試一次」）三種狀態。
 * 安全邊界: 科別與節點名稱來自管理員維護的 taxonomy，一律用 textContent 顯示（舊版用 innerHTML 拼字串）。
 * 維護提醒: 舊版 group/topics 兩層格式仍支援（renderLegacyTree）。
 * Round 3 Fix-4 v0.2（2026-12-12，審查 r3a M3）：樹裡來自主題索引的主題帶 slug，連結直接用 slug（不靠名稱轉址）。
 */
(function () {
  "use strict";

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }

  function statusBox(container, message, kind, retry) {
    container.textContent = "";
    var box = el("div", "rm-status" + (kind === "error" ? " rm-status--error" : ""));
    box.setAttribute("role", "status");
    if (kind === "loading") {
      var spin = el("span", "rm-spinner");
      spin.setAttribute("aria-hidden", "true");
      box.appendChild(spin);
    }
    box.appendChild(el("span", "", message));
    if (retry) {
      var button = el("button", "rm-btn rm-btn--secondary", "再試一次");
      button.type = "button";
      button.addEventListener("click", retry);
      box.appendChild(button);
    }
    container.appendChild(box);
  }

  document.addEventListener("DOMContentLoaded", function () {
    var dashboardView = document.getElementById("specialties-dashboard");
    var detailView = document.getElementById("specialty-detail-view");
    var gridContainer = document.getElementById("specialties-grid-container");
    var treeContainer = document.getElementById("specialty-tree-container");
    var detailTitle = document.getElementById("detail-topic-title");
    var breadTrail = document.getElementById("bread-trail");
    if (!gridContainer || !treeContainer) return;

    function setTrail(items) {
      breadTrail.textContent = "";
      items.forEach(function (item) {
        var sep = el("span", "bread-sep", "»");
        sep.setAttribute("aria-hidden", "true");
        breadTrail.appendChild(sep);
        if (item.id) {
          var button = el("button", "bread-link", item.name);
          button.type = "button";
          button.setAttribute("data-id", item.id);
          breadTrail.appendChild(button);
        } else {
          breadTrail.appendChild(el("span", "bread-current", item.name));
        }
      });
    }

    document.getElementById("dynamic-breadcrumb").addEventListener("click", function (event) {
      var target = event.target.closest ? event.target.closest(".bread-link") : null;
      if (!target) return;
      event.preventDefault();
      var level = target.getAttribute("data-level");
      var nodeId = target.getAttribute("data-id");
      if (level === "0") {
        dashboardView.hidden = false;
        detailView.hidden = true;
        breadTrail.textContent = "";
        var first = gridContainer.querySelector("button");
        if (first) first.focus();
      } else if (nodeId === "root") {
        detailView.scrollIntoView({ block: "start" });
      } else {
        var node = document.getElementById("tree-node-" + nodeId);
        if (node) {
          node.scrollIntoView({ block: "center" });
          var focusTarget = node.querySelector("button, a");
          if (focusTarget) focusTarget.focus();
        }
      }
    });

    function loadSpecialties() {
      statusBox(gridContainer, "正在載入科別…", "loading");
      fetch("/api/v1/specialties").then(function (res) {
        if (!res.ok) throw new Error("HTTP " + res.status);
        return res.json();
      }).then(function (json) {
        var list = (json && json.status === "success" && Array.isArray(json.data)) ? json.data : [];
        gridContainer.textContent = "";
        if (!list.length) {
          statusBox(gridContainer, "還沒有任何科別。請管理員到 Admin 的分類管理新增。", "empty");
          return;
        }
        list.forEach(function (sp) {
          var item = el("div", "specialty-item");
          var button = el("button", "specialty-link", sp.name);
          button.type = "button";
          button.addEventListener("click", function () { loadSpecialtyTree(sp.name); });
          item.appendChild(button);
          gridContainer.appendChild(item);
        });
      }).catch(function () {
        statusBox(gridContainer, "科別清單載入失敗。請確認網路後再試一次。", "error", loadSpecialties);
      });
    }

    function renderTreeLevel(nodes, container, currentPath) {
      nodes.forEach(function (node) {
        var isGroup = Array.isArray(node.children) && node.children.length > 0;
        var wrapper = el("li", isGroup ? "tree-group" : "tree-item-wrapper");
        wrapper.id = "tree-node-" + node.id;
        if (node.layer > 2) wrapper.classList.add("tree-indent");
        var myPath = currentPath.concat([{ id: node.id, name: node.name }]);
        if (isGroup) {
          var toggle = el("button", "tree-group-title collapsed");
          toggle.type = "button";
          toggle.setAttribute("aria-expanded", "false");
          toggle.appendChild(el("span", "", node.name));
          var children = el("ul", "tree-item-list hidden");
          children.id = "tree-children-" + node.id;
          toggle.setAttribute("aria-controls", children.id);
          renderTreeLevel(node.children, children, myPath);
          toggle.addEventListener("click", function () {
            setTrail(myPath);
            var open = children.classList.toggle("hidden") === false;
            toggle.classList.toggle("collapsed", !open);
            toggle.setAttribute("aria-expanded", String(open));
          });
          wrapper.appendChild(toggle);
          wrapper.appendChild(children);
        } else {
          var link = el("a", "tree-node-title tree-item-link", node.name);
          link.href = "/topic/" + encodeURIComponent(node.slug || node.name);
          wrapper.appendChild(link);
        }
        container.appendChild(wrapper);
      });
    }

    function renderLegacyTree(groups, spName) {
      groups.forEach(function (group) {
        var groupDiv = el("div", "tree-group");
        var toggle = el("button", "tree-group-title", group.group_name);
        toggle.type = "button";
        toggle.setAttribute("aria-expanded", "true");
        var ul = el("ul", "tree-item-list");
        (group.topics || []).forEach(function (topic) {
          var li = el("li");
          var link = el("a", "tree-item-link", topic.name);
          link.href = "/topic/" + encodeURIComponent(topic.name);
          li.appendChild(link);
          ul.appendChild(li);
        });
        toggle.addEventListener("click", function () {
          var open = ul.classList.toggle("hidden") === false;
          toggle.classList.toggle("collapsed", !open);
          toggle.setAttribute("aria-expanded", String(open));
          setTrail([{ id: "root", name: spName }, { name: group.group_name }]);
        });
        groupDiv.appendChild(toggle);
        groupDiv.appendChild(ul);
        treeContainer.appendChild(groupDiv);
      });
    }

    function loadSpecialtyTree(spName) {
      dashboardView.hidden = true;
      detailView.hidden = false;
      detailTitle.textContent = spName;
      setTrail([{ id: "root", name: spName }]);
      statusBox(treeContainer, "正在載入 " + spName + " 的主題…", "loading");
      fetch("/api/v1/specialties/" + encodeURIComponent(spName) + "/tree").then(function (res) {
        if (!res.ok) throw new Error("HTTP " + res.status);
        return res.json();
      }).then(function (json) {
        treeContainer.textContent = "";
        var tree = (json && json.status === "success" && Array.isArray(json.tree)) ? json.tree : [];
        if (!tree.length) {
          statusBox(treeContainer, "這個科別還沒有主題。請管理員到 Admin 的分類管理新增。", "empty");
        } else if (tree[0].children !== undefined) {
          var root = el("ul", "tree-root");
          renderTreeLevel(tree, root, [{ id: "root", name: spName }]);
          treeContainer.appendChild(root);
        } else {
          renderLegacyTree(tree, spName);
        }
        detailTitle.focus();
      }).catch(function () {
        statusBox(treeContainer, spName + " 的主題載入失敗。請確認網路後再試一次。", "error", function () { loadSpecialtyTree(spName); });
      });
    }

    loadSpecialties();
  });
})();
