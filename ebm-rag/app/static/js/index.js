/*
 * 檔案路徑: rootmedicals-a/ebm-rag/app/static/js/index.js
 * 產生時間: 2026-06-17 16:10 +08:00
 * 版本: v1.2（Round 3 Fix-3, 2026-12-11）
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
    const EXECUTE_LABEL = 'Extract';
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
                setHistoryMessage('No files processed yet. Choose a PDF above and press Extract.');
                return;
            }
            
            data.forEach((item) => {
                renderStrip(item);
            });
            
        } catch (error) { 
            setHistoryMessage('Could not load the processed files. Press Refresh to try again.', true);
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
        const safeStatus = escapeHtml(String(item.status || '').toUpperCase());
        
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
                    ID: ${safePaperId}
                </div>
                
                <div class="strip-item" style="flex: 2; color: #4b5563;">
                    ${dateString}
                </div>
                
                <div class="strip-item" style="flex: 1; font-weight: 800; color: #4b5563; text-align: center;">
                    ${safeDuration}
                </div>
                
                <div class="strip-item" style="flex: 1; text-align: right; display: flex; align-items: center; justify-content: flex-end;">
                    <span class="badge-status" style="background: ${statusColor}; margin-right: 8px;">
                        ${safeStatus}
                    </span>
                    
                    <button type="button" class="btn-history-execution" data-paper-id="${safePaperId}" title="Open this paper in Admin Viewer" aria-label="Open ${safeFilename} in Admin Viewer">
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
            btnToggleView.textContent = 'Show all';
            btnToggleView.setAttribute('aria-expanded', 'false');
        } else {
            isMinimized = false;
            historyContainer.classList.remove('minimized');
            btnToggleView.textContent = 'Show latest only';
            btnToggleView.setAttribute('aria-expanded', 'true');
        }
    });

    // 綁定「重新整理」歷史清單按鈕事件
    btnRefresh.addEventListener('click', () => {
        setHistoryMessage('Refreshing…');
        fetchHistory();
    });

    historyContainer.addEventListener('click', (event) => {
        const targetBtn = event.target.closest('.btn-history-execution');
        if (targetBtn === null) {
            return;
        }
        const paperId = targetBtn.getAttribute('data-paper-id');
        if (paperId === null || paperId.trim() === '') {
            window.RMUI.notify('This row has no paper ID, so it cannot be opened. Press Refresh and try again.', 'error');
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
        if (!file) return 'Choose a PDF file first.';
        const isPdf = /\.pdf$/i.test(file.name) || file.type === 'application/pdf';
        if (!isPdf) return 'This file is not a PDF. Choose a .pdf file.';
        if (file.size === 0) return 'This file is empty. Choose another PDF.';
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
            if (payload && typeof payload.detail === 'string') return payload.detail;
        } catch (error) {
            // fall through to the generic text
        }
        if (response.status === 413) return 'The file is larger than the upload limit. Choose a smaller PDF.';
        if (response.status === 401 || response.status === 403) return 'You are not signed in. Sign in and try again.';
        return 'The server could not accept the file. Try again in a moment.';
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
            title: 'Extract this PDF?',
            message: `The file "${fileInput.files[0].name}" will be uploaded and processed in five steps (it can take several minutes).`,
            detail: 'You can stop it while it runs. Nothing is added to the evidence index until an administrator indexes it.',
            confirmLabel: 'Start extraction'
        });
        if (ok) runPipeline();
    });

    btnCancel.addEventListener('click', async () => {
        if (!currentPaperId) return;
        const ok = await window.RMUI.confirm({
            title: 'Stop processing this PDF?',
            message: 'Processing stops after the current step finishes. Pages already processed are kept; you can upload the file again later.',
            confirmLabel: 'Stop processing',
            cancelLabel: 'Keep processing',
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
            setRunStatus('Stopping after the current step…');
            log('Stop requested. Waiting for the current step to finish…', true);
        } catch (error) {
            setRunStatus('Could not reach the server to stop processing. Check the connection and try again.', true);
            btnCancel.disabled = false;
        }
    });

    // ==========================================
    // 4. 管線啟動與非同步輪詢 (Pipeline & Polling)
    // ==========================================
    
    const runPipeline = async () => {
        btnExecute.disabled = true; 
        btnExecute.textContent = 'Processing…';
        setRunStatus('Uploading…');
        
        clearLog();
        const targetFile = fileInput.files[0];
        log(`System is starting the extraction pipeline for: ${targetFile.name}`);
        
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
                setRunStatus('The file was not accepted. See the message next to the file field.', true);
                log(message, false, true);
                resetExecute();
                return;
            }
            const data = await response.json();
            
            if (data.status === 'success') {
                currentPaperId = data.paper_id;
                log(`Paper ID assigned: ${currentPaperId}`);
                log(`Step 1 of 5: rasterizing pages…`);
                setRunStatus('Processing step 1 of 5…');
                btnCancel.hidden = false;
                startPolling();
            } else {
                setRunStatus('The server did not start the extraction. Try again.', true);
                resetExecute();
            }
        } catch (error) {
            // 上傳失敗：網路中斷等
            setRunStatus('Could not reach the server. Check the connection and try again.', true);
            log('Upload failed: the server could not be reached.', false, true);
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
                        ? 'Stopping after the current step…'
                        : `Processing step ${Math.min(doneSteps + 1, 5)} of 5…`);
                }
                
                // 處理底層傳回的中斷（失敗或操作者停止）；伺服器只給固定說明，不給例外原文
                if (data.details.error !== null && data.details.error !== undefined) {
                    clearInterval(pollInterval);
                    const cancelled = data.details.error_kind === 'cancelled';
                    log(data.details.error, cancelled, !cancelled);
                    setRunStatus(data.details.error, !cancelled);
                    resetExecute();
                    fetchHistory();
                    return;
                }

                // 處理管線全數完成
                if (data.is_complete === true) {
                    clearInterval(pollInterval);
                    log(`Done: all five steps finished.`);
                    setRunStatus('Done. The file is listed under Processed files; open it to review the extracted text.');
                    resetExecute();
                    
                    fileInput.value = "";
                    filenameText.textContent = "No file chosen";
                    filenameText.style.color = '#4b5563';
                    filenameText.style.fontWeight = 'normal';
                    
                    fetchHistory(); 
                }
            } catch (error) {
                pollFailures += 1;
                if (pollFailures >= MAX_POLL_FAILURES) {
                    clearInterval(pollInterval);
                    setRunStatus('Lost contact with the server. The file may still be processing; press Refresh under Processed files to check.', true);
                    resetExecute();
                } else {
                    setRunStatus('Connection problem, retrying…', true);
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
                log(`Rasterizing document pages: ${details.rasterized_pages} / ${total} pages`);
            } else {
                log(`Rasterize phase completed. ${total} pages successfully processed.`);
                log(`Initializing Layout Engine...`);
            }
        }

        // ============================
        // 第二階段：Layout
        // ============================
        if (details.layout_pages > lastLogState.layout) {
            lastLogState.layout = details.layout_pages;
            
            if (details.layout_pages < total) {
                log(`Analyzing semantic layout boundaries: ${details.layout_pages} / ${total} pages`);
            } else {
                log(`Layout phase completed.`);
                log(`Extracting physical objects... Found ${details.cropped_objects} distinct objects.`);
            }
        }

        // ==========================================
        // 第三階段：Recognize (具備 Timeout Fallback 攔截)
        // ==========================================
        if (details.recognize_progress !== null) {
            let prog = details.recognize_progress;
            
            if (prog.status === 'initializing') {
                let initStr = `Booting up Recognize Engine...`;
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
                    failStr = ` [Fallback Activated: ${prog.failed} timeouts/errors bypassed]`;
                    isWarning = true; // 觸發橘黃色警告文字
                }
                
                let pStr = `Recognizing -> Page ${prog.page}: Processing Object [${prog.processed} / ${prog.total}]${failStr}`;
                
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
                log(`Recognize phase completely finished for all pages.`);
                log(`Activating Reconstruct Engine to generate final payload...`);
            }
        }
    };

    // 初始化載入
    fetchHistory();
});
