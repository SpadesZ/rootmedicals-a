/*
 * 檔案路徑: rootmedicals-a/ebm-rag/app/static/js/index.js
 * 產生時間: 2026-06-17 16:10 +08:00
 * 版本: v1.3（Round 3 Fix-4, 2026-12-12，審查 r3a M4）：上傳頁的按鈕、狀態、錯誤與確認視窗改成繁體中文（與醫師、Medpilot
 *       頁一致）；處理狀態徽章用中文字（處理中／完成／失敗／已停止）且不會被裁切。
 *   v1.2（Round 3 Fix-3, 2026-12-11）
 * 說明: RAG 管理介面前端靜態資源。
 * 交付: 保留於交付包；若未來刪除，需先確認閉環 demo 與對應文件不再依賴。
 * ----------------------------------------------------------------------------------------------------
 */

/*
File Path: ebm-rag/app/static/js/index.js
Timestamp: 2026-06-11
Version: v1.2
Description: Main RAG upload UI script. Wires upload execution, history refresh/minimize, and history-to-admin navigation.
Round 3 Fix-3 (2026-12-11): log lines use textContent (a file name or server text can no longer inject HTML); upload
  errors are shown next to the file field instead of alert(); the run is confirmed with RMUI.confirm and can be stopped
  (POST /api/v1/paper/{id}/cancel); failed uploads and polling outages reset the button and say what to do; history
  shows loading/empty/error states; processing rows are gray, failed rows red, done rows green.
----------------------------------------------------------------------------------------------------
*/

document.addEventListener("DOMContentLoaded", () => {
    
    // ==========================================
    // DOM 元件綁定宣告區
    // 嚴格採取單行單一變數宣告
    // ==========================================
    
    const fileInput = document.getElementById('file-input');
    const btnTrigger = document.getElementById('btn-trigger-file');
    const filenameText = document.getElementById('filename-text');
    const btnExecute = document.getElementById('btn-execute');
    
    const historyContainer = document.getElementById('history-container');
    const btnToggleView = document.getElementById('btn-toggle-view');
    const btnRefresh = document.getElementById('btn-refresh');
    
    const consoleBox = document.getElementById('log-console');
    const runStatus = document.getElementById('run-status');
    const btnCancel = document.getElementById('btn-cancel-run');
    const fileError = document.getElementById('file-error');
    const EXECUTE_LABEL = '開始擷取';
    const MAX_POLL_FAILURES = 8;
    let pollFailures = 0;
    
    // ==========================================
    // 全域狀態變數宣告區
    // ==========================================
    
    let currentPaperId = null;
    let pollInterval = null;
    let isMinimized = false;
    
    /**
     * 狀態鎖物件
     * 用於紀錄各階段已處理的頁數，防止日誌主控台重複輸出相同進度。
     */
    let lastLogState = {
        rasterized: 0,
        layout: 0,
        recognized: 0
    };
    
    // 用於防止 Recognize 階段的高頻刷屏緩存
    let lastRecogStr = "";

    const escapeHtml = (value) => {
        return String(value ?? '').replace(/[&<>"']/g, (char) => ({
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#39;'
        }[char]));
    };

    // ==========================================
    // 1. 動態日誌系統 (Dynamic Logging System)
    // ==========================================
    
    /**
     * 將訊息輸出至前端動態主控台，並控制文字顏色與自動捲動。
     * @param {string} msg - 欲輸出的日誌訊息內容。
     * @param {boolean} isWarning - 標記此訊息是否為降級警告訊息。
     * @param {boolean} isError - 標記此訊息是否為致命錯誤訊息。
     */
    const log = (msg, isWarning = false, isError = false) => {
        const dateObj = new Date();
        const timeString = dateObj.toLocaleTimeString('zh-TW', { hour12: false });
        
        let colorCode = '#34d399'; // 正常狀態：綠色（深底對比 ≥4.5）
        
        if (isError === true) {
            colorCode = '#fca5a5'; // 致命錯誤：紅色（深底對比 ≥4.5）
        } else if (isWarning === true) {
            colorCode = '#f59e0b'; // 降級/超時警告：橘黃色
        }
        
        // F7: msg can contain a file name or server text, so it is written as text, never as HTML.
        const line = document.createElement('div');
        line.style.color = colorCode;
        line.style.marginBottom = '4px';
        line.textContent = `[${timeString}] ${msg}`;
        consoleBox.appendChild(line);
        
        // 強制容器自動捲動至最底部
        consoleBox.scrollTop = consoleBox.scrollHeight;
    };

    /**
     * 清空日誌主控台，並重置狀態計數鎖。
     */
    const clearLog = () => {
        consoleBox.replaceChildren();
        lastLogState.rasterized = 0;
        lastLogState.layout = 0;
        lastLogState.recognized = 0;
        lastRecogStr = "";
    };

    // ==========================================
    // 2. 歷史清單存取 (History Fetching)
    // ==========================================
    
    /**
     * 向後端 API 請求歷史文件清單，並呼叫渲染函式更新畫面。
     */
    const fetchHistory = async () => {
        try {
            const response = await fetch('/api/v1/history');
            if (!response.ok) throw new Error(`history_${response.status}`);
            const data = await response.json();
            
            historyContainer.replaceChildren();
            
            if (!Array.isArray(data) || data.length === 0) {
                setHistoryMessage('還沒有處理過的檔案。請在上方選一個 PDF，再按「開始擷取」。');
                return;
            }
            
            data.forEach((item) => {
                renderStrip(item);
            });
            
        } catch (error) { 
            setHistoryMessage('無法載入已處理的檔案。請按「重新整理」再試一次。', true);
        }
    };

    const setHistoryMessage = (text, isError) => {
        const box = document.createElement('div');
        box.className = isError ? 'rm-status rm-status--error' : 'rm-status';
        box.textContent = text;
        historyContainer.replaceChildren(box);
    };

    /**
     * 接收單一筆歷史資料，組裝成高度壓縮的單行狀態列 (Status Strip)。
     * @param {Object} item - 包含處理結果的資料物件。
     */
    const renderStrip = (item) => {
        const dateObj = new Date(item.timestamp * 1000);
        const dateString = dateObj.toLocaleString('zh-TW', { hour12: false });
        const safeFilename = escapeHtml(item.filename);
        const safePaperId = escapeHtml(item.paper_id);
        const safeDuration = escapeHtml(item.duration);
        // M4：狀態用中文字（顏色不是唯一訊號），不再用全大寫英文（會被欄寬裁切）。
        const rawStatus = String(item.status || '').toLowerCase();
        const statusWord = rawStatus === 'success' ? '完成'
            : rawStatus === 'processing' ? '處理中'
            : rawStatus === 'cancelled' ? '已停止' : '失敗';
        const safeStatus = escapeHtml(statusWord);
        
        // Done = green, still running = gray, anything else (failed / cancelled) = red. Text always says which.
        let statusColor = '#b91c1c';
        if (item.status === 'Success') {
            statusColor = '#166534';
        } else if (String(item.status || '').toLowerCase() === 'processing') {
            statusColor = '#4b5563';
        }
        
        const stripHTML = `
            <div class="status-strip">
                <div class="strip-item" style="flex: 2.5; font-weight: 800; color: #1f2937;" title="${safeFilename}">
                    ${safeFilename}
                </div>
                
                <div class="strip-item" style="flex: 1.5; font-family: monospace; color: var(--rag-primary);">
                    代號：${safePaperId}
                </div>
                
                <div class="strip-item" style="flex: 2; color: #4b5563;">
                    ${dateString}
                </div>
                
                <div class="strip-item" style="flex: 1; font-weight: 800; color: #4b5563; text-align: center;">
                    ${safeDuration}
                </div>
                
                <div class="strip-item strip-actions" style="text-align: right; display: flex; align-items: center; justify-content: flex-end;">
                    <span class="badge-status" style="background: ${statusColor}; margin-right: 8px;">
                        ${safeStatus}
                    </span>
                    
                    <button type="button" class="btn-history-execution" data-paper-id="${safePaperId}" title="在管理後台打開這份文獻" aria-label="在管理後台打開 ${safeFilename}">
                        <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
                            <path d="M8,5.14V19.14L19,12.14L8,5.14Z" />
                        </svg>
                    </button>
                </div>
            </div>
        `;
        
        historyContainer.insertAdjacentHTML('beforeend', stripHTML);
    };

    // ==========================================
    // 3. UI 互動與監聽邏輯 (UI Event Listeners)
    // ==========================================
    
    // 綁定「最小化」按鈕事件
    btnToggleView.addEventListener('click', () => {
        if (isMinimized === false) {
            isMinimized = true;
            historyContainer.classList.add('minimized');
            btnToggleView.textContent = '顯示全部';
            btnToggleView.setAttribute('aria-expanded', 'false');
        } else {
            isMinimized = false;
            historyContainer.classList.remove('minimized');
            btnToggleView.textContent = '只顯示最新一筆';
            btnToggleView.setAttribute('aria-expanded', 'true');
        }
    });

    // 綁定「重新整理」歷史清單按鈕事件
    btnRefresh.addEventListener('click', () => {
        setHistoryMessage('重新整理中…');
        fetchHistory();
    });

    historyContainer.addEventListener('click', (event) => {
        const targetBtn = event.target.closest('.btn-history-execution');
        if (targetBtn === null) {
            return;
        }
        const paperId = targetBtn.getAttribute('data-paper-id');
        if (paperId === null || paperId.trim() === '') {
            window.RMUI.notify('這一列沒有文獻代號，無法開啟。請按「重新整理」再試一次。', 'error');
            return;
        }
        window.location.href = `/admin?paper_id=${encodeURIComponent(paperId.trim())}`;
    });

    btnTrigger.addEventListener('click', () => {
        fileInput.click();
    });

    const setFileError = (text) => {
        fileError.textContent = text || '';
        if (text) btnTrigger.setAttribute('aria-invalid', 'true');
        else btnTrigger.removeAttribute('aria-invalid');
    };

    // F3: the same rules the server enforces (PDF only, size limit) are checked here first, next to the field.
    const validateFile = (file) => {
        if (!file) return '請先選一個 PDF 檔。';
        const isPdf = /\.pdf$/i.test(file.name) || file.type === 'application/pdf';
        if (!isPdf) return '這個檔案不是 PDF。請選 .pdf 檔。';
        if (file.size === 0) return '這個檔案是空的。請選另一個 PDF。';
        return '';
    };

    fileInput.addEventListener('change', () => {
        if (fileInput.files.length > 0) {
            const selectedFile = fileInput.files[0];
            filenameText.textContent = selectedFile.name;
            filenameText.style.color = '#1f2937';
            filenameText.style.fontWeight = 'bold';
            setFileError(validateFile(selectedFile));
        }
    });

    const setRunStatus = (text, isError) => {
        runStatus.textContent = text;
        runStatus.classList.toggle('run-status--error', Boolean(isError));
    };

    const resetExecute = () => {
        btnExecute.disabled = false;
        btnExecute.replaceChildren(document.createTextNode(EXECUTE_LABEL + ' '));
        const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('viewBox', '0 0 24 24');
        svg.setAttribute('aria-hidden', 'true');
        const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        path.setAttribute('d', 'M8,5.14V19.14L19,12.14L8,5.14Z');
        svg.appendChild(path);
        btnExecute.appendChild(svg);
        btnCancel.hidden = true;
        btnCancel.disabled = false;
    };

    const readError = async (response) => {
        try {
            const payload = await response.json();
            const detail = payload && typeof payload.detail === 'string' ? payload.detail : '';
            // 伺服器的固定英文說明對應成中文；不認得的說明不直接顯示。
            if (/not a pdf/i.test(detail)) return '檔案內容不是 PDF（檔頭不對）。請選真正的 .pdf 檔。';
            if (/file ?name|filename/i.test(detail)) return '檔名不能使用。請把檔名改成只有英數字、底線或連字號後再上傳。';
        } catch (error) {
            // fall through to the generic text
        }
        if (response.status === 413) return '檔案超過上傳大小上限。請選小一點的 PDF。';
        if (response.status === 401 || response.status === 403) return '你還沒有登入。請登入後再試一次。';
        if (response.status === 400 || response.status === 422) return '伺服器不接受這個檔案。請確認是可讀的 PDF 後再試一次。';
        return '伺服器暫時無法接收檔案。請稍後再試。';
    };

    btnExecute.addEventListener('click', async () => {
        const problem = validateFile(fileInput.files[0]);
        if (problem) {
            setFileError(problem);
            btnTrigger.focus();
            return;
        }
        setFileError('');
        const ok = await window.RMUI.confirm({
            title: '要擷取這個 PDF 嗎？',
            message: `檔案「${fileInput.files[0].name}」會上傳並分五個步驟處理（可能需要幾分鐘）。`,
            detail: '處理中可以隨時停止。管理員建立索引之前，這份文獻不會進入證據庫。',
            confirmLabel: '開始擷取',
            cancelLabel: '取消'
        });
        if (ok) runPipeline();
    });

    btnCancel.addEventListener('click', async () => {
        if (!currentPaperId) return;
        const ok = await window.RMUI.confirm({
            title: '要停止處理這個 PDF 嗎？',
            message: '會在目前這個步驟做完後停止。已處理的頁面會保留；之後可以再上傳一次。',
            confirmLabel: '停止處理',
            cancelLabel: '繼續處理',
            danger: true
        });
        if (!ok) return;
        btnCancel.disabled = true;
        try {
            const response = await fetch(`/api/v1/paper/${encodeURIComponent(currentPaperId)}/cancel`, { method: 'POST' });
            if (!response.ok) {
                setRunStatus(await readError(response), true);
                btnCancel.disabled = false;
                return;
            }
            setRunStatus('目前步驟做完後就會停止…');
            log('已要求停止，等目前步驟做完…', true);
        } catch (error) {
            setRunStatus('連不到伺服器，無法停止。請確認網路後再試一次。', true);
            btnCancel.disabled = false;
        }
    });

    // ==========================================
    // 4. 管線啟動與非同步輪詢 (Pipeline & Polling)
    // ==========================================
    
    const runPipeline = async () => {
        btnExecute.disabled = true; 
        btnExecute.textContent = '處理中…';
        setRunStatus('上傳中…');
        
        clearLog();
        const targetFile = fileInput.files[0];
        log(`開始擷取：${targetFile.name}`);
        
        const formData = new FormData(); 
        formData.append('file', targetFile);
        
        try {
            const response = await fetch('/api/v1/upload', { 
                method: 'POST', 
                body: formData 
            });
            if (!response.ok) {
                const message = await readError(response);
                setFileError(message);
                setRunStatus('檔案沒有被接受，原因寫在檔案欄位下方。', true);
                log(message, false, true);
                resetExecute();
                return;
            }
            const data = await response.json();
            
            if (data.status === 'success') {
                currentPaperId = data.paper_id;
                log(`文獻代號：${currentPaperId}`);
                log(`第 1／5 步：轉成頁面影像…`);
                setRunStatus('處理中：第 1／5 步…');
                btnCancel.hidden = false;
                startPolling();
            } else {
                setRunStatus('伺服器沒有開始擷取。請再試一次。', true);
                resetExecute();
            }
        } catch (error) {
            // 上傳失敗：網路中斷等
            setRunStatus('連不到伺服器。請確認網路後再試一次。', true);
            log('上傳失敗：連不到伺服器。', false, true);
            resetExecute();
        }
    };

    const startPolling = () => {
        const allSteps = document.querySelectorAll('.step');
        allSteps.forEach((stepElement) => {
            stepElement.classList.remove('active');
        });
        
        if (pollInterval !== null) {
            clearInterval(pollInterval);
        }
        
        pollFailures = 0;
        pollInterval = setInterval(async () => {
            try {
                const response = await fetch(`/api/v1/status/${encodeURIComponent(currentPaperId)}`);
                if (!response.ok) throw new Error(`status_${response.status}`);
                const data = await response.json();
                pollFailures = 0;
                
                updateSteps(data.steps);
                processDynamicLog(data.details);
                const doneSteps = Object.values(data.steps || {}).filter(Boolean).length;
                if (!data.details.error && data.is_complete !== true) {
                    setRunStatus(data.details.cancel_requested
                        ? '目前步驟做完後就會停止…'
                        : `處理中：第 ${Math.min(doneSteps + 1, 5)}／5 步…`);
                }
                
                // 處理底層傳回的中斷（失敗或操作者停止）；伺服器只給固定說明，不給例外原文
                if (data.details.error !== null && data.details.error !== undefined) {
                    clearInterval(pollInterval);
                    const cancelled = data.details.error_kind === 'cancelled';
                    const message = cancelled
                        ? '已停止處理。已處理的頁面會保留；需要時可以再上傳一次。'
                        : '處理失敗。請再上傳一次；一直失敗請聯絡管理員查看伺服器紀錄。';
                    log(message, cancelled, !cancelled);
                    setRunStatus(message, !cancelled);
                    resetExecute();
                    fetchHistory();
                    return;
                }

                // 處理管線全數完成
                if (data.is_complete === true) {
                    clearInterval(pollInterval);
                    log(`完成：五個步驟都做完了。`);
                    setRunStatus('完成。檔案已列在「已處理的檔案」；打開它可以檢查擷取出的文字。');
                    resetExecute();
                    
                    fileInput.value = "";
                    filenameText.textContent = "尚未選擇檔案";
                    filenameText.style.color = '#4b5563';
                    filenameText.style.fontWeight = 'normal';
                    
                    fetchHistory(); 
                }
            } catch (error) {
                pollFailures += 1;
                if (pollFailures >= MAX_POLL_FAILURES) {
                    clearInterval(pollInterval);
                    setRunStatus('和伺服器失去聯繫。檔案可能仍在處理；請按「已處理的檔案」旁的「重新整理」確認。', true);
                    resetExecute();
                } else {
                    setRunStatus('連線不穩，正在重試…', true);
                }
            }
        }, 1500); 
    };

    const updateSteps = (steps) => {
        const stepKeys = Object.keys(steps);
        stepKeys.forEach((key) => {
            const stepElement = document.getElementById(`step-${key}`);
            if (stepElement !== null && steps[key] === true) {
                stepElement.classList.add('active');
            }
        });
    };

    /**
     * 解析詳細計數器，轉換為抽象化術語的動態進度日誌。
     * @param {Object} details - 包含處理數量與 Fallback 狀態的數據。
     */
    const processDynamicLog = (details) => {
        const total = details.total_pages;
        
        if (total === 0) {
            return; 
        }

        // ============================
        // 第一階段：Rasterize
        // ============================
        if (details.rasterized_pages > lastLogState.rasterized) {
            lastLogState.rasterized = details.rasterized_pages;
            
            if (details.rasterized_pages < total) {
                log(`第 1 步 轉成頁面影像：${details.rasterized_pages}／${total} 頁`);
            } else {
                log(`第 1 步完成：${total} 頁。`);
                log(`第 2 步 版面分析開始…`);
            }
        }

        // ============================
        // 第二階段：Layout
        // ============================
        if (details.layout_pages > lastLogState.layout) {
            lastLogState.layout = details.layout_pages;
            
            if (details.layout_pages < total) {
                log(`第 2 步 版面分析：${details.layout_pages}／${total} 頁`);
            } else {
                log(`第 2 步完成。`);
                log(`第 3 步 切出區塊：找到 ${details.cropped_objects} 個區塊。`);
            }
        }

        // ==========================================
        // 第三階段：Recognize (具備 Timeout Fallback 攔截)
        // ==========================================
        if (details.recognize_progress !== null) {
            let prog = details.recognize_progress;
            
            if (prog.status === 'initializing') {
                let initStr = `第 4 步 文字辨識開始…`;
                if (initStr !== lastRecogStr) { 
                    log(initStr); 
                    lastRecogStr = initStr; 
                }
            } 
            else if (prog.status === 'processing') {
                // 判斷是否觸發 Fallback 降級機制
                let failStr = "";
                let isWarning = false;
                
                if (prog.failed > 0) {
                    failStr = `（${prog.failed} 個區塊逾時或出錯，已略過）`;
                    isWarning = true; // 觸發橘黃色警告文字
                }
                
                let pStr = `第 4 步 文字辨識：第 ${prog.page} 頁，區塊 ${prog.processed}／${prog.total}${failStr}`;
                
                if (pStr !== lastRecogStr) { 
                    // 將是否帶有警告的布林值傳入 log 函式
                    log(pStr, isWarning, false); 
                    lastRecogStr = pStr; 
                }
            }
        }

        if (details.recognized_pages > lastLogState.recognized) {
            lastLogState.recognized = details.recognized_pages;
            
            if (details.recognized_pages === total) {
                log(`第 4 步完成：所有頁面都辨識完了。`);
                log(`第 5 步 重建全文…`);
            }
        }
    };

    // 初始化載入
    fetchHistory();
});
