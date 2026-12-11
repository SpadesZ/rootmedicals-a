/*
 * 模組定位: llmebm 動態 Topic Page（specialty.html）的頁面控制器。
 * 主要責任: 左右窗格收合與拖曳、載入 sidebar 章節樹（universal + custom）、展開/收合全部；章節內容交給 topic_content.js。
 * 呼叫來源: app/templates/specialty.html（在 auth_fetch.js、rm_ui.js、app.js、topic_content.js 之後載入）。
 * 輸入契約: <body data-topic-name> 由伺服器以 Jinja autoescape 寫入；GET /api/v1/topic/{topic}/sidebar。
 * 輸出契約: 章節按鈕只用 textContent/createElement 建立；載入中、空白、錯誤（含再試一次）三種狀態都看得到。
 * 安全邊界: 不使用 innerHTML，不把 topic 名稱插進 script（CSP script-src 'self' 不允許 inline script）。
 * 維護提醒: 改 data-slot-id 或 ARIA 時同步 topic_content.js 與 test_topic_content_contract.py。
 * 版本: v0.1（2026-12-11, Round 3 Fix-3 / F7 CSP、U5）：從 specialty.html inline script 移出；錯誤狀態改中文並加再試一次。
 * ----------------------------------------------------------------------------------------------------
 */
    document.addEventListener('DOMContentLoaded', async () => {
        const topicName = document.body.dataset.topicName || '';
        const container = document.getElementById('sidebar-menu-container');

        // --- 視窗控制與拖曳 (Resizable Panes) 邏輯 ---
        const paneLeft = document.getElementById('pane-left');
        const paneMiddle = document.getElementById('pane-middle');
        const paneRight = document.getElementById('pane-right');
        const resizerLeft = document.getElementById('resizer-left');
        const resizerRight = document.getElementById('resizer-right');
        const btnCloseLeft = document.getElementById('btn-close-left');
        const btnCloseRight = document.getElementById('btn-close-right');
        const btnRestoreLeft = document.getElementById('btn-restore-left');
        const btnRestoreRight = document.getElementById('btn-restore-right');
        const btnFullscreen = document.getElementById('btn-fullscreen');

        window.TopicContent.initNavigation(document);

        const narrowLayout = window.matchMedia('(max-width: 900px)');
        let isLeftHidden = narrowLayout.matches; let isRightHidden = narrowLayout.matches;
        let collapsedByResponsiveLayout = narrowLayout.matches;

        function applyPaneVisibility() {
            paneLeft.classList.toggle('pane-hidden', isLeftHidden);
            resizerLeft.classList.toggle('pane-hidden', isLeftHidden);
            btnRestoreLeft.style.display = isLeftHidden ? 'inline-block' : 'none';
            paneRight.classList.toggle('pane-hidden', isRightHidden);
            resizerRight.classList.toggle('pane-hidden', isRightHidden);
            btnRestoreRight.style.display = isRightHidden ? 'inline-block' : 'none';
        }

        // ponytail: 900px 以下只自動收合一次；若未來需要持久化，改由 user-state API 記錄 pane 狀態。
        function syncResponsivePanes(event) {
            if (event.matches) {
                isLeftHidden = true;
                isRightHidden = true;
                collapsedByResponsiveLayout = true;
            } else if (collapsedByResponsiveLayout) {
                isLeftHidden = false;
                isRightHidden = false;
                collapsedByResponsiveLayout = false;
            }
            applyPaneVisibility();
        }

        applyPaneVisibility();
        narrowLayout.addEventListener('change', syncResponsivePanes);

        function toggleLeftPane() {
            isLeftHidden = !isLeftHidden;
            applyPaneVisibility();
        }

        function toggleRightPane() {
            isRightHidden = !isRightHidden;
            applyPaneVisibility();
        }

        btnCloseLeft.addEventListener('click', toggleLeftPane);
        btnRestoreLeft.addEventListener('click', toggleLeftPane);
        btnCloseRight.addEventListener('click', toggleRightPane);
        btnRestoreRight.addEventListener('click', toggleRightPane);

        btnFullscreen.addEventListener('click', () => {
            if (!isLeftHidden) toggleLeftPane();
            if (!isRightHidden) toggleRightPane();
        });

        let isDragging = false; let currentResizer = null;
        function initDrag(e, resizer) {
            isDragging = true; currentResizer = resizer;
            document.body.style.cursor = 'col-resize';
            paneLeft.classList.add('dragging'); paneMiddle.classList.add('dragging'); paneRight.classList.add('dragging');
        }

        resizerLeft.addEventListener('mousedown', (e) => initDrag(e, 'left'));
        resizerRight.addEventListener('mousedown', (e) => initDrag(e, 'right'));

        document.addEventListener('mousemove', (e) => {
            if (!isDragging) return;
            const containerWidth = document.body.clientWidth;
            if (currentResizer === 'left') {
                let newBasis = (e.clientX / containerWidth) * 100;
                if (newBasis > 10 && newBasis < 50) paneLeft.style.flexBasis = `${newBasis}%`;
            } else if (currentResizer === 'right') {
                let newBasis = ((containerWidth - e.clientX) / containerWidth) * 100;
                if (newBasis > 10 && newBasis < 50) paneRight.style.flexBasis = `${newBasis}%`;
            }
        });

        document.addEventListener('mouseup', () => {
            if (isDragging) {
                isDragging = false; currentResizer = null; document.body.style.cursor = 'default';
                paneLeft.classList.remove('dragging'); paneMiddle.classList.remove('dragging'); paneRight.classList.remove('dragging');
            }
        });

        // --- 動態撈取 Sidebar 資料 (Universal + Custom) ---
        function showSidebarError() {
            const failure = document.createElement('div');
            failure.className = 'rm-status rm-status--error';
            failure.setAttribute('role', 'alert');
            const text = document.createElement('span');
            text.textContent = '章節目錄載入失敗。請檢查網路後再試一次。';
            const retry = document.createElement('button');
            retry.type = 'button';
            retry.className = 'rm-btn rm-btn--secondary';
            retry.textContent = '再試一次';
            retry.addEventListener('click', loadSidebar);
            failure.append(text, retry);
            container.replaceChildren(failure);
        }

        async function loadSidebar() {
            const loading = document.createElement('div');
            loading.className = 'rm-status';
            loading.setAttribute('role', 'status');
            loading.textContent = '正在載入章節目錄…';
            container.replaceChildren(loading);
            try {
                const res = await fetch(`/api/v1/topic/${encodeURIComponent(topicName)}/sidebar`);
                const json = await res.json();

                if (!res.ok || json.status !== 'success') throw new Error('sidebar_' + res.status);
                {
                    container.replaceChildren();
                    const hasUniversal = Array.isArray(json.tree.universal) && json.tree.universal.length > 0;
                    const hasCustom = Array.isArray(json.tree.custom) && json.tree.custom.length > 0;
                    if (!hasUniversal && !hasCustom) {
                        const empty = document.createElement('p');
                        empty.className = 'rm-status';
                        empty.textContent = '這個主題還沒有章節。請到管理頁建立章節，或回首頁選其他主題。';
                        container.appendChild(empty);
                    }

                    if(json.tree.universal) {
                        renderSidebar(json.tree.universal, container);
                    }

                    if(json.tree.custom && json.tree.custom.length > 0) {
                        const divider = document.createElement('div');
                        divider.className = 'sb-group-header';
                        divider.textContent = 'Specialized Features';
                        container.appendChild(divider);

                        renderSidebar(json.tree.custom, container);
                    }
                    window.TopicContent.initTopicTools(document, json.tree);
                }
            } catch (err) {
                showSidebarError();
            }
        }
        await loadSidebar();

        function renderSidebar(nodes, parentEl) {
            nodes.forEach(node => {
                const isGroup = node.children && node.children.length > 0;
                const nodeDiv = document.createElement('div');
                nodeDiv.className = 'sb-node';
                nodeDiv.dataset.slotId = node.slot_id;
                nodeDiv.dataset.slotLevel = String(node.layer);
                nodeDiv.dataset.contentStatus = node.content_status || 'empty';

                if (isGroup) {
                    const titleDiv = document.createElement('div');
                    titleDiv.className = `sb-title layer-${node.layer}`;
                    const selectButton = document.createElement('button');
                    selectButton.type = 'button';
                    selectButton.className = 'sb-select';
                    selectButton.textContent = node.name;
                    setSlotAttributes(selectButton, node);

                    const expandButton = document.createElement('button');
                    expandButton.type = 'button';
                    expandButton.className = 'sb-expand sb-icon';
                    expandButton.textContent = '❯';
                    expandButton.setAttribute('aria-label', `Expand ${node.name}`);
                    expandButton.setAttribute('aria-expanded', 'false');
                    
                    const childrenContainer = document.createElement('div');
                    childrenContainer.className = 'sb-children';
                    childrenContainer.id = `children-${node.slot_id.replace(/[^a-zA-Z0-9_-]/g, '-')}`;
                    expandButton.setAttribute('aria-controls', childrenContainer.id);
                    
                    renderSidebar(node.children, childrenContainer);
                    
                    expandButton.addEventListener('click', () => {
                        const isExpanded = titleDiv.classList.contains('expanded');
                        if (isExpanded) {
                            titleDiv.classList.remove('expanded');
                            childrenContainer.classList.remove('show');
                            expandButton.setAttribute('aria-expanded', 'false');
                        } else {
                            titleDiv.classList.add('expanded');
                            childrenContainer.classList.add('show');
                            expandButton.setAttribute('aria-expanded', 'true');
                        }
                    });

                    window.TopicContent.bindSlotButton(selectButton, node);
                    titleDiv.appendChild(selectButton);
                    titleDiv.appendChild(expandButton);
                    nodeDiv.appendChild(titleDiv);
                    nodeDiv.appendChild(childrenContainer);
                } else {
                    const leafLink = document.createElement('button');
                    leafLink.type = 'button';
                    leafLink.className = `sb-leaf layer-${node.layer}`;
                    leafLink.textContent = node.name;
                    setSlotAttributes(leafLink, node);
                    window.TopicContent.bindSlotButton(leafLink, node);
                    nodeDiv.appendChild(leafLink);
                }
                parentEl.appendChild(nodeDiv);
            });
        }

        function setSlotAttributes(element, node) {
            element.dataset.slotId = node.slot_id;
            element.dataset.slotLevel = String(node.layer);
            element.dataset.contentStatus = node.content_status || 'empty';
            element.dataset.allowedBlocks = JSON.stringify(node.allowed_blocks || []);
        }

        document.getElementById('btn-expand-all').addEventListener('click', () => {
            document.querySelectorAll('.sb-title').forEach(t => t.classList.add('expanded'));
            document.querySelectorAll('.sb-expand').forEach(t => t.setAttribute('aria-expanded', 'true'));
            document.querySelectorAll('.sb-children').forEach(c => c.classList.add('show'));
        });

        document.getElementById('btn-collapse-all').addEventListener('click', () => {
            document.querySelectorAll('.sb-title').forEach(t => t.classList.remove('expanded'));
            document.querySelectorAll('.sb-expand').forEach(t => t.setAttribute('aria-expanded', 'false'));
            document.querySelectorAll('.sb-children').forEach(c => c.classList.remove('show'));
        });
    });
