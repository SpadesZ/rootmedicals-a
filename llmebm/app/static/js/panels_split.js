/*
 * 檔案路徑: rootmedicals-a/llmebm/app/static/js/panels_split.js
 * 產生時間: 2026-06-17 16:10 +08:00
 * 版本: v0.6（2026-12-22 Fix 9）：Medpilot 面板按 Esc 關閉、焦點回按鈕（審查 r3e L-1）；safety_caution（OD-19）→ 最多黃燈。
 * 前版 v0.5（2026-12-12 Round 3 Fix-4，審查 r3a L1/L2）：空白問題在輸入框下寫「請先輸入問題。」並用 aria-describedby 連到輸入框；
 *   打開 Medpilot 時焦點移到輸入框、關閉時回到按鈕；頁首「跳到 Medpilot」連結直接打開並聚焦。
 * 前版 v0.4（2026-12-12 Round 3 Fix-3）：證據服務停機時回 503 不再被說成「伺服器尚未設定金鑰」；
 *   只有 error_code=auth_not_configured 的 503 才是金鑰問題，其他 503 顯示「證據服務暫時無法使用」＋再試一次。
 * 前版 v0.3（2026-12-11 Round 3 Fix-3）：結論先行、共用燈號、[n] 引用開來源卡（原文段落）、證據強度白話、
 *   證據不足獨立狀態＋下一步、分階段等待＋取消、中文錯誤訊息與登入重試。
 * 前版: v0.2-Medpilot 顯示檢索端證據等級與低等級證據標示（Round 2 Fix-2 / 審查 N4）
 * 說明: llmebm 分欄互動與 Medpilot 唯讀單輪 EBM 問答 UI。
 * 交付: 保留於交付包；若未來刪除，需先確認閉環 demo 與對應文件不再依賴。
 * ----------------------------------------------------------------------------------------------------
 */

/*
# 路徑: rootmedicals-a/llmebm/app/static/js/panels_split.js
# 版本: v0.5
# 更版時間: 2026-05-07 12:46
# 說明: 
#   1. 嚴格遵守第二定律：完全保留 v0.3 原有左右欄位控制與所有防呆註解。
#   2. 保留原有的 Medpilot-fab 與 floating-chat-widget ID 選取，新增 medpilot-fab 與 llm_qa_window 的相容綁定。
# ----------------------------------------------------------------------------------------------------
*/

document.addEventListener('DOMContentLoaded', function() {
    
    // ==========================================
    // 區塊 1: 基礎欄位拖曳與縮放 (原 v0.2 邏輯保留)
    // ==========================================
    const resizerLeft = document.getElementById('resizer-left');
    const resizerRight = document.getElementById('resizer-right');
    const panelLeft = document.getElementById('panel-left');
    const panelMiddle = document.getElementById('panel-middle');
    const panelRight = document.getElementById('panel-right');
    const container = document.querySelector('.split-layout');

    if (panelLeft && panelMiddle) {
        panelLeft.style.width = '20%';
        panelMiddle.style.flex = '1 1 0%';
    }

    let isResizing = false;
    let currentResizer = null;
    const MIN_DRAG_PERCENT = 5;

    if (resizerLeft) {
        resizerLeft.addEventListener('mousedown', function(e) {
            isResizing = true;
            currentResizer = 'left';
            resizerLeft.classList.add('active');
            document.body.style.cursor = 'col-resize';
            document.body.style.userSelect = 'none';
        });
    }

    // 防呆保留：防止舊版右側拖曳桿報錯
    if (resizerRight) {
        resizerRight.addEventListener('mousedown', function(e) {
            isResizing = true;
            currentResizer = 'right';
            document.body.style.userSelect = 'none';
        });
    }

    document.addEventListener('mousemove', function(e) {
        if (!isResizing || !container) return;
        const containerRect = container.getBoundingClientRect();
        const totalWidth = containerRect.width;

        if (currentResizer === 'left') {
            let newLeftWidth = ((e.clientX - containerRect.left) / totalWidth) * 100;
            newLeftWidth = Math.max(MIN_DRAG_PERCENT, Math.min(newLeftWidth, 80));
            panelLeft.style.width = `${newLeftWidth}%`;
        }
    });

    document.addEventListener('mouseup', function() {
        if (isResizing) {
            isResizing = false;
            currentResizer = null;
            if (resizerLeft) resizerLeft.classList.remove('active');
            document.body.style.cursor = 'default';
            document.body.style.userSelect = 'auto';
        }
    });

    // 縮放按鈕邏輯保留
    const btns = document.querySelectorAll('.btn-minimize-toggle');
    btns.forEach(btn => {
        btn.addEventListener('click', function() {
            const targetId = this.getAttribute('data-target');
            const targetPanel = document.getElementById(targetId);
            if (!targetPanel) return;

            const isMinimized = targetPanel.classList.contains('is-minimized');
            if (!isMinimized) {
                targetPanel.setAttribute('data-saved-width', targetPanel.style.width || targetPanel.style.flex);
                if (targetId === 'panel-middle') {
                    targetPanel.style.flex = '0 0 45px';
                } else {
                    targetPanel.style.width = '45px';
                }
                targetPanel.classList.add('is-minimized');
                this.textContent = '[+]';
            } else {
                if (targetId === 'panel-middle') {
                    targetPanel.style.flex = targetPanel.getAttribute('data-saved-width') || '1 1 0%';
                } else {
                    targetPanel.style.width = targetPanel.getAttribute('data-saved-width') || '20%';
                }
                targetPanel.classList.remove('is-minimized');
                this.textContent = '[-]';
            }
        });
    });

    // ==========================================
    // 區塊 2: [新增] 懸浮視窗交互邏輯 (Floating Widget)
    // ==========================================
    
    // [擴充] 同時選取舊版與新版 ID，確保絕對相容不報錯
    const fab = document.getElementById('Medpilot-fab') || document.getElementById('medpilot-fab');
    const widget = document.getElementById('floating-chat-widget') || document.getElementById('llm_qa_window');
    const btnClose = document.getElementById('btn-close-widget');
    const header = document.getElementById('chat-widget-header');

    // 1. 顯示 / 隱藏切換
    if (fab && widget && btnClose) {
        // Fix-4 L2：打開時焦點直接進輸入框（鍵盤使用者不用再 Tab 一輪）；關閉時回到 FAB。
        const openMedpilot = () => {
            widget.style.display = 'flex';
            fab.style.display = 'none'; // 開啟視窗時隱藏 FAB
            fab.setAttribute('aria-expanded', 'true');
            const input = document.getElementById('llm-chat-input-float');
            if (input) input.focus();
        };
        fab.addEventListener('click', openMedpilot);
        const skip = document.getElementById('skip-to-medpilot');
        if (skip) {
            skip.addEventListener('click', (event) => {
                event.preventDefault();
                openMedpilot();
            });
        }

        const closeMedpilot = () => {
            widget.style.display = 'none';
            fab.style.display = 'block'; // 關閉視窗時恢復 FAB
            fab.setAttribute('aria-expanded', 'false');
            fab.focus();
        };
        btnClose.addEventListener('click', closeMedpilot);
        // Fix 9（審查 r3e L-1）：面板是 role="dialog"，Esc 關閉並把焦點還給按鈕（來源卡開著時由來源卡自己先處理 Esc）。
        widget.addEventListener('keydown', (event) => {
            if (event.key === 'Escape' && !event.defaultPrevented && widget.style.display !== 'none') {
                event.preventDefault();
                closeMedpilot();
            }
        });
    }

    // 2. 視窗拖曳 (Draggable) 邏輯
    let isWidgetDragging = false;
    let dragStartX, dragStartY, widgetInitialX, widgetInitialY;

    if (header && widget) {
        header.addEventListener('mousedown', (e) => {
            // 避免點擊關閉按鈕時觸發拖曳
            if (e.target.tagName.toLowerCase() === 'button') return;
            
            isWidgetDragging = true;
            dragStartX = e.clientX;
            dragStartY = e.clientY;
            
            // 取得視窗當前絕對位置
            widgetInitialX = widget.offsetLeft;
            widgetInitialY = widget.offsetTop;
            
            document.body.style.userSelect = 'none'; // 防止拖曳時反白文字
        });

        document.addEventListener('mousemove', (e) => {
            if (!isWidgetDragging) return;
            
            const dx = e.clientX - dragStartX;
            const dy = e.clientY - dragStartY;
            
            // 覆寫 bottom/right 定位，改由 left/top 絕對控制
            widget.style.bottom = 'auto';
            widget.style.right = 'auto';
            widget.style.left = `${widgetInitialX + dx}px`;
            widget.style.top = `${widgetInitialY + dy}px`;
        });

        document.addEventListener('mouseup', () => {
            if (isWidgetDragging) {
                isWidgetDragging = false;
                document.body.style.userSelect = 'auto';
            }
        });
    }

    // ==========================================
    // 區塊 3: Medpilot 單輪 EBM 問答；所有動態文字使用 textContent，citation 只採後端驗證結果。
    // ==========================================
    const btnSendFloat = document.getElementById('btn-send-chat-float');
    const inputFloat = document.getElementById('llm-chat-input-float');
    const historyFloat = document.getElementById('chat-history-float');

    if (btnSendFloat && inputFloat && historyFloat) {
        const scrollHistory = () => { historyFloat.scrollTop = historyFloat.scrollHeight; };

        const appendMessage = (role, text, className = 'system-msg') => {
            const message = document.createElement('div');
            message.className = `chat-msg ${className}`;
            const label = document.createElement('strong');
            label.textContent = `${role}: `;
            message.appendChild(label);
            message.appendChild(document.createTextNode(text));
            historyFloat.appendChild(message);
            scrollHistory();
            return message;
        };

        const RM = window.RMUI;
        let answerCount = 0;

        // Round 3 Fix-3：結論先行；證據強度用白話（不顯示 Level_x）；每段的 [n] 可點開來源卡看原文；
        // 證據不足是獨立狀態（灰色＋下一步）；警示只顯示伺服器給的固定文字。
        // Fix 5（審查 r3b H-1）：問題描述的病人命中硬禁忌（safety_review）→ 一律橘燈「先覆核」，證據等級不影響。
        const strengthLight = (payload) => {
            if (payload.kind !== 'evidence_answer') return 'gray';
            if (payload.safety_review === true) return 'orange';
            // Fix 9（擁有者決定 OD-19）：問題裡有沒被明確否定的出血相關字 → 最多黃燈。
            if (payload.safety_caution === true) return 'yellow';
            return payload.evidence_grade === 'high_grade' ? 'green' : 'yellow';
        };

        const appendEvidenceAnswer = (payload) => {
            answerCount += 1;
            const light = strengthLight(payload);
            const message = document.createElement('div');
            message.className = `chat-msg system-msg medpilot-${payload.kind || 'answer'} rm-panel rm-panel--${light}`;
            const head = document.createElement('div');
            head.className = 'medpilot-head';
            const badge = RM.lightBadge(light);
            if (payload.kind !== 'evidence_answer') {
                badge.lastChild.textContent = '證據不足';
            }
            head.appendChild(badge);
            message.appendChild(head);
            const conclusion = document.createElement('p');
            conclusion.className = 'medpilot-conclusion';
            conclusion.textContent = payload.answer || '沒有收到回答。';
            message.appendChild(conclusion);
            // Fix 6（審查 r3c H-1）：綠燈固定說明禁忌檢查的範圍（只認常見寫法、只查出血與過敏性休克）。
            if (light === 'green') message.appendChild(RM.greenScopeNote());

            const citations = payload.citations || [];
            const citeKey = (index) => `mp-${answerCount}-${index}`;
            citations.forEach((citation, i) => {
                const index = citation.index || i + 1;
                RM.registerCitation(citeKey(index), Object.assign({}, citation, { index }));
            });
            const citeFor = (index, claim) => {
                const citation = citations.find((c, i) => (c.index || i + 1) === index);
                if (!citation) return null;
                RM.registerCitation(citeKey(index) + '-' + claim.length, Object.assign({}, citation, { index, claim }));
                return RM.citeButton(index, citeKey(index) + '-' + claim.length, citation.title || citation.paper_id);
            };

            (payload.sections || []).forEach(section => {
                const heading = document.createElement('h4');
                heading.textContent = section.topic || '證據摘要';
                const body = document.createElement('p');
                body.textContent = `${section.text || ''} `;
                const indexes = (section.supporting_citation_indexes && section.supporting_citation_indexes.length)
                    ? section.supporting_citation_indexes : (section.citation_indexes || []);
                indexes.forEach(index => {
                    const button = citeFor(index, section.text || '');
                    if (button) body.appendChild(button);
                });
                const meta = document.createElement('div');
                meta.className = 'chat-meta';
                meta.textContent = RM.strengthText(section.evidence_level)
                    + (section.evidence_strength === 'high_grade' ? '' : ' · 只有低等級證據支持');
                message.append(heading, body, meta);
            });

            if ((payload.warnings || []).length) {
                const list = document.createElement('ul');
                list.className = 'rm-reasons medpilot-warnings';
                payload.warnings.forEach(warning => {
                    const item = document.createElement('li');
                    item.textContent = warning.message || RM.reasonText(warning.code);
                    list.appendChild(item);
                });
                const title = document.createElement('h4');
                title.textContent = '請注意';
                message.append(title, list);
            }

            if (payload.kind !== 'evidence_answer') {
                const title = document.createElement('h4');
                title.textContent = '你可以這樣做';
                const steps = document.createElement('ul');
                steps.className = 'rm-reasons';
                ['把問題寫得更具體：加上診斷與想確認的處置（例如「心房顫動 抗凝血 出血風險」）。',
                 '換成英文醫學名詞再問一次。',
                 '如果這個主題應該有指引，請管理員把文獻加入索引。'].forEach(text => {
                    const item = document.createElement('li');
                    item.textContent = text;
                    steps.appendChild(item);
                });
                message.append(title, steps);
            }

            if (citations.length) {
                const citationHeading = document.createElement('h4');
                citationHeading.textContent = `來源（${citations.length}）`;
                const list = document.createElement('ol');
                list.className = 'chat-citations';
                citations.forEach((citation, i) => {
                    const index = citation.index || i + 1;
                    const item = document.createElement('li');
                    const open = document.createElement('button');
                    open.type = 'button';
                    open.className = 'rm-cite medpilot-source';
                    open.setAttribute('data-cite', citeKey(index));
                    open.textContent = citation.title || citation.paper_id;
                    item.appendChild(open);
                    const meta = [citation.year, citation.journal].filter(Boolean).join(' · ');
                    if (meta) item.appendChild(document.createTextNode(` ${meta}`));
                    list.appendChild(item);
                });
                message.append(citationHeading, list);
            }

            if (payload.query_id) {
                const queryMeta = document.createElement('div');
                queryMeta.className = 'chat-meta';
                queryMeta.textContent = `查詢編號（回報問題時提供）：${payload.query_id}`;
                message.appendChild(queryMeta);
            }
            historyFloat.appendChild(message);
            // Fix 7（審查 r3d L-1）：捲到這一則回答的開頭（燈號與第一句結論），不是捲到最底。
            historyFloat.scrollTop += message.getBoundingClientRect().top - historyFloat.getBoundingClientRect().top;
        };

        const appendRetryableError = (text, query, action) => {
            const message = appendMessage('Medpilot', text, 'system-msg chat-error');
            const retry = document.createElement('button');
            retry.type = 'button';
            retry.className = 'chat-retry';
            retry.textContent = action ? action.label : '再試一次';
            retry.addEventListener('click', () => {
                const run = () => { inputFloat.value = query; submitQuery(); };
                if (action) action.run().then(ok => { if (ok) run(); });
                else run();
            });
            message.appendChild(retry);
        };

        let activeController = null;

        const showPending = () => {
            const pending = document.createElement('div');
            pending.className = 'chat-msg system-msg chat-pending rm-status';
            pending.setAttribute('role', 'status');
            const spinner = document.createElement('span');
            spinner.className = 'rm-spinner';
            spinner.setAttribute('aria-hidden', 'true');
            const label = document.createElement('span');
            label.textContent = '第 1 步／共 3 步：搜尋本地文獻…';
            const cancel = document.createElement('button');
            cancel.type = 'button';
            cancel.className = 'chat-retry';
            cancel.id = 'medpilot-cancel';
            cancel.textContent = '取消';
            cancel.addEventListener('click', () => { if (activeController) activeController.abort('cancelled'); });
            pending.append(spinner, label, cancel);
            historyFloat.appendChild(pending);
            scrollHistory();
            const timers = [
                window.setTimeout(() => { label.textContent = '第 2 步／共 3 步：產生回答…'; }, 2500),
                window.setTimeout(() => { label.textContent = '第 3 步／共 3 步：逐句核對引用的證據…'; }, 8000),
                window.setTimeout(() => { label.textContent = '還在核對證據，最長約 2 分鐘；可以按「取消」。'; }, 25000),
            ];
            return { remove: () => { timers.forEach(window.clearTimeout); pending.remove(); } };
        };

        const submitQuery = async () => {
            const text = inputFloat.value.trim();
            if (btnSendFloat.disabled) return;
            const questionError = document.getElementById('medpilot-question-error');
            if (!text) {
                // Fix-4 L1：除了紅框，也用文字說清楚（螢幕閱讀器經 aria-describedby 讀到）。
                inputFloat.setAttribute('aria-invalid', 'true');
                if (questionError) questionError.textContent = '請先輸入問題。';
                inputFloat.focus();
                return;
            }
            inputFloat.removeAttribute('aria-invalid');
            if (questionError) questionError.textContent = '';

            appendMessage('你', text, 'user-msg');
            inputFloat.value = '';
            btnSendFloat.disabled = true;
            inputFloat.disabled = true;
            const pending = showPending();
            const controller = new AbortController();
            activeController = controller;
            let timedOut = false;
            const timeoutId = window.setTimeout(() => { timedOut = true; controller.abort('timeout'); }, 125000);

            try {
                const response = await fetch('/api/v1/medpilot/query', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json', 'Accept': 'application/json'},
                    body: JSON.stringify({query: text}),
                    signal: controller.signal,
                });
                const payload = await response.json().catch(() => ({}));
                // 503 means two different things: the server has no key configured (auth body, error_code
                // auth_not_configured) or the evidence service behind Medpilot is down. Only the first is an auth problem.
                const authNotConfigured = response.status === 503 && payload.error_code === 'auth_not_configured';
                if (response.status === 401 || authNotConfigured) {
                    // M4-6: Medpilot needs a RootMedicals session (auth_fetch.js opens the sign-in form).
                    const authError = new Error('auth');
                    authError.authStatus = response.status;
                    throw authError;
                }
                if (!response.ok) {
                    const httpError = new Error('http');
                    httpError.httpStatus = response.status;
                    throw httpError;
                }
                pending.remove();
                appendEvidenceAnswer(payload);
            } catch (error) {
                pending.remove();
                const aborted = error && error.name === 'AbortError' || controller.signal.aborted;
                if (aborted && !timedOut) {
                    appendRetryableError('已取消這次查詢。', text);
                } else if (!navigator.onLine) {
                    appendRetryableError('瀏覽器目前離線。請連上網路後再試一次。', text);
                } else if (error.authStatus === 401) {
                    appendRetryableError('查詢證據需要先登入。', text, { label: '登入後重試', run: () => window.rootmedicalsSignIn() });
                } else if (error.authStatus === 503) {
                    appendRetryableError('伺服器尚未設定金鑰，暫時不能查詢。請聯絡系統管理員。', text);
                } else if (timedOut) {
                    appendRetryableError('查詢超過 2 分鐘沒有完成。請再試一次，或把問題寫得更具體。', text);
                } else if (error.httpStatus === 422) {
                    appendRetryableError('問題格式不正確：請輸入 1 到 2000 字的文字。', text);
                } else if (error.httpStatus === 429) {
                    appendRetryableError('查詢太頻繁，請等一分鐘後再試。', text);
                } else {
                    appendRetryableError('證據服務暫時無法使用。請稍後再試；若持續發生請聯絡管理員。', text);
                }
            } finally {
                window.clearTimeout(timeoutId);
                activeController = null;
                btnSendFloat.disabled = false;
                inputFloat.disabled = false;
                inputFloat.focus();
            }
        };

        btnSendFloat.addEventListener('click', submitQuery);

        // 支援 Enter 鍵快速送出 (Shift+Enter 換行)
        inputFloat.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                btnSendFloat.click();
            }
        });
    }
});
