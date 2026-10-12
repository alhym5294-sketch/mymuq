/**
 * ================================================================
 * Dalal AI Smart Assistant - Full Featured Implementation V2
 * 
 * Features:
 * - Text messaging with real-time responses
 * - File upload (images, documents, CVs)
 * - Voice input with transcription
 * - Camera capture
 * - Conversation history
 * - Settings management
 * - Rich result cards
 * - Auto-scroll, typing indicators
 * - Error handling and recovery
 * ================================================================
 */

class DalalAIAssistant {
    constructor(options = {}) {
        // Configuration
        this.config = {
            apiBaseUrl: options.apiBaseUrl || '/api/ai/smart/',
            csrfToken: options.csrfToken || this.getCsrfToken(),
            userId: options.userId || null,
            userName: options.userName || 'User',
            maxFileSize: 10 * 1024 * 1024, // 10MB
            maxChars: 2000,
            autoScroll: true,
            soundEnabled: true,
            notificationsEnabled: true,
        };

        // State
        this.state = {
            conversationId: this.generateConversationId(),
            messages: [],
            isTyping: false,
            isRecording: false,
            mediaRecorder: null,
            recordingStartTime: null,
            currentFile: null,
            settings: this.loadSettings(),
        };

        // DOM Elements
        this.elements = {
            // Messages
            messagesContainer: document.getElementById('messagesContainer'),
            typingIndicator: document.getElementById('typingIndicator'),
            
            // Input
            messageInput: document.getElementById('messageInput'),
            sendBtn: document.getElementById('sendBtn'),
            charCount: document.getElementById('charCount'),
            
            // File Upload
            fileUploadBtn: document.getElementById('fileUploadBtn'),
            fileInput: document.getElementById('fileInput'),
            filePreviewArea: document.getElementById('filePreviewArea'),
            filePreviewContent: document.getElementById('filePreviewContent'),
            removeFileBtn: document.getElementById('removeFileBtn'),
            
            // Voice
            voiceInputBtn: document.getElementById('voiceInputBtn'),
            voiceRecordingIndicator: document.getElementById('voiceRecordingIndicator'),
            recordingTimer: document.getElementById('recordingTimer'),
            stopRecordingBtn: document.getElementById('stopRecordingBtn'),
            
            // Camera
            cameraBtn: document.getElementById('cameraBtn'),
            
            // Conversations
            conversationsList: document.getElementById('conversationsList'),
            conversationSearch: document.getElementById('conversationSearch'),
            newChatBtn: document.getElementById('newChatBtn'),
            
            // Header actions
            settingsBtn: document.getElementById('settingsBtn'),
            clearChatBtn: document.getElementById('clearChatBtn'),
            fullscreenBtn: document.getElementById('fullscreenBtn'),
            
            // Settings
            settingsPanel: document.getElementById('settingsPanel'),
            closeSettingsBtn: document.getElementById('closeSettingsBtn'),
        };

        // Initialize
        this.init();
    }

    /**
     * ================================================================
     * INITIALIZATION
     * ================================================================
     */

    init() {
        console.log('Initializing Dalal AI Assistant...');
        
        this.setupEventListeners();
        this.setupKeyboardShortcuts();
        this.loadConversationHistory();
        this.setupQuickActions();
        
        // Focus input
        if (this.elements.messageInput) {
            this.elements.messageInput.focus();
        }

        console.log('Dalal AI Assistant initialized successfully');
    }

    setupEventListeners() {
        // Input events
        if (this.elements.messageInput) {
            this.elements.messageInput.addEventListener('input', () => this.handleInputChange());
            this.elements.messageInput.addEventListener('keydown', (e) => this.handleKeyDown(e));
        }

        if (this.elements.sendBtn) {
            this.elements.sendBtn.addEventListener('click', () => this.sendMessage());
        }

        // File upload
        if (this.elements.fileUploadBtn) {
            this.elements.fileUploadBtn.addEventListener('click', () => this.elements.fileInput.click());
        }

        if (this.elements.fileInput) {
            this.elements.fileInput.addEventListener('change', (e) => this.handleFileSelect(e));
        }

        if (this.elements.removeFileBtn) {
            this.elements.removeFileBtn.addEventListener('click', () => this.removeFile());
        }

        // Voice
        if (this.elements.voiceInputBtn) {
            this.elements.voiceInputBtn.addEventListener('click', () => this.toggleVoiceRecording());
        }

        if (this.elements.stopRecordingBtn) {
            this.elements.stopRecordingBtn.addEventListener('click', () => this.stopVoiceRecording());
        }

        // Camera
        if (this.elements.cameraBtn) {
            this.elements.cameraBtn.addEventListener('click', () => this.captureFromCamera());
        }

        // Header actions
        if (this.elements.newChatBtn) {
            this.elements.newChatBtn.addEventListener('click', () => this.startNewConversation());
        }

        if (this.elements.clearChatBtn) {
            this.elements.clearChatBtn.addEventListener('click', () => this.clearCurrentChat());
        }

        if (this.elements.settingsBtn) {
            this.elements.settingsBtn.addEventListener('click', () => this.openSettings());
        }

        if (this.elements.closeSettingsBtn) {
            this.elements.closeSettingsBtn.addEventListener('click', () => this.closeSettings());
        }

        if (this.elements.fullscreenBtn) {
            this.elements.fullscreenBtn.addEventListener('click', () => this.toggleFullscreen());
        }

        // Conversation search
        if (this.elements.conversationSearch) {
            this.elements.conversationSearch.addEventListener('input', (e) => this.searchConversations(e.target.value));
        }
    }

    setupKeyboardShortcuts() {
        document.addEventListener('keydown', (e) => {
            // Ctrl/Cmd + K: Focus input
            if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
                e.preventDefault();
                this.elements.messageInput?.focus();
            }

            // Ctrl/Cmd + N: New conversation
            if ((e.ctrlKey || e.metaKey) && e.key === 'n') {
                e.preventDefault();
                this.startNewConversation();
            }

            // Escape: Close settings
            if (e.key === 'Escape' && this.elements.settingsPanel?.style.display !== 'none') {
                this.closeSettings();
            }
        });
    }

    setupQuickActions() {
        document.querySelectorAll('.quick-action-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                const message = btn.dataset.message;
                if (message) {
                    this.sendMessage(message);
                }
            });
        });
    }

    /**
     * ================================================================
     * MESSAGING
     * ================================================================
     */

    handleInputChange() {
        const input = this.elements.messageInput;
        if (!input) return;

        const length = input.value.length;
        
        // Update character count
        if (this.elements.charCount) {
            this.elements.charCount.textContent = `${length}/${this.config.maxChars}`;
            
            if (length > this.config.maxChars * 0.9) {
                this.elements.charCount.style.color = 'var(--error-color)';
            } else {
                this.elements.charCount.style.color = 'var(--text-muted)';
            }
        }

        // Auto-resize textarea
        input.style.height = 'auto';
        input.style.height = Math.min(input.scrollHeight, 200) + 'px';

        // Enable/disable send button
        if (this.elements.sendBtn) {
            this.elements.sendBtn.disabled = length === 0 && !this.state.currentFile;
        }
    }

    handleKeyDown(e) {
        // Enter without Shift: Send message
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            this.sendMessage();
        }
    }

    async sendMessage(overrideMessage = null) {
        const message = overrideMessage || this.elements.messageInput?.value.trim();
        
        if (!message && !this.state.currentFile) {
            return;
        }

        // Add user message to UI
        this.addUserMessage(message, this.state.currentFile);

        // Clear input
        if (this.elements.messageInput && !overrideMessage) {
            this.elements.messageInput.value = '';
            this.elements.messageInput.style.height = 'auto';
            this.handleInputChange();
        }

        // Store current file reference before clearing
        const fileToSend = this.state.currentFile;

        // Clear file preview
        this.removeFile();

        // Show typing indicator
        this.showTypingIndicator();

        try {
            let responseData;

            if (fileToSend) {
                // Send file with message
                responseData = await this.sendFileMessage(message, fileToSend);
            } else {
                // Send text only
                responseData = await this.sendTextMessage(message);
            }

            // Hide typing indicator
            this.hideTypingIndicator();

            // Add assistant response
            this.addAssistantMessage(responseData);

            // Play sound if enabled
            if (this.config.soundEnabled) {
                this.playNotificationSound();
            }

        } catch (error) {
            console.error('Error sending message:', error);
            this.hideTypingIndicator();
            this.addErrorMessage('عذراً، حدث خطأ أثناء إرسال الرسالة. يرجى المحاولة مرة أخرى.');
        }
    }

    async sendTextMessage(message) {
        const response = await fetch(`${this.config.apiBaseUrl}chat/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': this.config.csrfToken,
            },
            body: JSON.stringify({
                message: message,
                conversation_id: this.state.conversationId,
                user_id: this.config.userId,
            }),
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        return await response.json();
    }

    async sendFileMessage(message, file) {
        const formData = new FormData();
        formData.append('file', file.raw);
        formData.append('message', message || '');
        formData.append('conversation_id', this.state.conversationId);
        formData.append('user_id', this.config.userId || '');
        formData.append('file_type', file.type);

        const response = await fetch(`${this.config.apiBaseUrl}upload/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': this.config.csrfToken,
            },
            body: formData,
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        return await response.json();
    }

    addUserMessage(text, file = null) {
        const template = document.getElementById('userMessageTemplate');
        if (!template) return;

        const messageEl = template.content.cloneNode(true);
        const contentEl = messageEl.querySelector('.message-content');
        const timeEl = messageEl.querySelector('.message-time');

        // Set message content
        if (file) {
            contentEl.innerHTML = `
                ${text ? `<p>${this.escapeHtml(text)}</p>` : ''}
                <div class="attached-file">
                    <span class="file-icon">${this.getFileIcon(file.type)}</span>
                    <span class="file-name">${this.escapeHtml(file.name)}</span>
                </div>
            `;
        } else {
            contentEl.innerHTML = this.formatMessage(text);
        }

        // Set time
        timeEl.textContent = this.getCurrentTime();

        // Append to container
        this.elements.messagesContainer.appendChild(messageEl);
        
        // Store in state
        this.state.messages.push({
            role: 'user',
            content: text,
            file: file,
            timestamp: Date.now(),
        });

        // Scroll to bottom
        if (this.config.autoScroll) {
            this.scrollToBottom();
        }
    }

    addAssistantMessage(data) {
        const template = document.getElementById('assistantMessageTemplate');
        if (!template) return;

        const messageEl = template.content.cloneNode(true);
        const contentEl = messageEl.querySelector('.message-content');
        const timeEl = messageEl.querySelector('.message-time');

        // Set message content
        const message = data.response || data.message || '';
        contentEl.innerHTML = this.formatMessage(message);

        // Add result cards if available
        if (data.results && data.results.length > 0) {
            const resultsContainer = document.createElement('div');
            resultsContainer.className = 'results-container';
            
            data.results.forEach(result => {
                const card = this.createResultCard(result);
                resultsContainer.appendChild(card);
            });

            contentEl.appendChild(resultsContainer);
        }

        // Set time
        timeEl.textContent = this.getCurrentTime();

        // Append to container
        this.elements.messagesContainer.appendChild(messageEl);

        // Store in state
        this.state.messages.push({
            role: 'assistant',
            content: message,
            data: data,
            timestamp: Date.now(),
        });

        // Scroll to bottom
        if (this.config.autoScroll) {
            this.scrollToBottom();
        }
    }

    addErrorMessage(errorText) {
        const template = document.getElementById('assistantMessageTemplate');
        if (!template) return;

        const messageEl = template.content.cloneNode(true);
        const contentEl = messageEl.querySelector('.message-content');
        const timeEl = messageEl.querySelector('.message-time');

        contentEl.innerHTML = `
            <div class="error-message">
                <span class="error-icon">⚠️</span>
                <p>${this.escapeHtml(errorText)}</p>
            </div>
        `;

        timeEl.textContent = this.getCurrentTime();

        this.elements.messagesContainer.appendChild(messageEl);
        
        if (this.config.autoScroll) {
            this.scrollToBottom();
        }
    }

    createResultCard(result) {
        const template = document.getElementById('resultCardTemplate');
        if (!template) {
            console.error('Result card template not found');
            return document.createElement('div');
        }

        const cardEl = template.content.cloneNode(true);
        const card = cardEl.querySelector('.result-card');

        // Set image
        const img = card.querySelector('.result-card-image img');
        if (img && result.image) {
            img.src = result.image;
            img.alt = result.title;
        }

        // Set badge
        const badge = card.querySelector('.result-badge');
        if (badge && result.badge) {
            badge.textContent = result.badge;
        }

        // Set title
        const title = card.querySelector('.result-title');
        if (title) {
            title.textContent = result.title;
        }

        // Set location
        const location = card.querySelector('.result-location');
        if (location && result.location) {
            location.innerHTML = `📍 ${result.location}`;
        }

        // Set price
        const price = card.querySelector('.result-price');
        if (price && result.price) {
            price.textContent = result.price;
        }

        // Set specs
        const specs = card.querySelector('.result-specs');
        if (specs && result.specs) {
            specs.innerHTML = result.specs.map(spec => 
                `<span class="spec-item">${spec}</span>`
            ).join('');
        }

        // Set action buttons
        const primaryBtn = card.querySelector('.primary-btn');
        if (primaryBtn && result.url) {
            primaryBtn.onclick = () => window.location.href = result.url;
        }

        const secondaryBtn = card.querySelector('.secondary-btn');
        if (secondaryBtn && result.contact_url) {
            secondaryBtn.onclick = () => window.location.href = result.contact_url;
        }

        return card;
    }

    formatMessage(text) {
        if (!text) return '';

        // Escape HTML first
        let formatted = this.escapeHtml(text);

        // Convert markdown-style formatting
        formatted = formatted
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/`(.*?)`/g, '<code>$1</code>')
            .replace(/\n/g, '<br>');

        // Convert URLs to links
        formatted = formatted.replace(
            /(https?:\/\/[^\s<]+)/g,
            '<a href="$1" target="_blank" rel="noopener noreferrer">$1</a>'
        );

        return formatted;
    }

    showTypingIndicator() {
        if (this.elements.typingIndicator) {
            this.elements.typingIndicator.style.display = 'flex';
            this.state.isTyping = true;
            
            if (this.config.autoScroll) {
                this.scrollToBottom();
            }
        }
    }

    hideTypingIndicator() {
        if (this.elements.typingIndicator) {
            this.elements.typingIndicator.style.display = 'none';
            this.state.isTyping = false;
        }
    }

    /**
     * ================================================================
     * FILE HANDLING
     * ================================================================
     */

    handleFileSelect(event) {
        const file = event.target.files[0];
        if (!file) return;

        // Check file size
        if (file.size > this.config.maxFileSize) {
            alert(`حجم الملف كبير جداً. الحد الأقصى هو ${this.config.maxFileSize / (1024 * 1024)}MB`);
            return;
        }

        // Determine file type
        const fileType = this.getFileType(file);

        // Create file object
        const fileObj = {
            name: file.name,
            size: file.size,
            type: fileType,
            raw: file,
        };

        // Show preview
        this.showFilePreview(fileObj);

        // Store in state
        this.state.currentFile = fileObj;

        // Enable send button
        if (this.elements.sendBtn) {
            this.elements.sendBtn.disabled = false;
        }

        // Reset file input
        event.target.value = '';
    }

    getFileType(file) {
        const mimeType = file.type;
        const extension = file.name.split('.').pop().toLowerCase();

        if (mimeType.startsWith('image/')) return 'image';
        if (mimeType === 'application/pdf') return 'pdf';
        if (mimeType.includes('word') || ['doc', 'docx'].includes(extension)) return 'document';
        if (['txt', 'text'].includes(extension)) return 'text';
        if (mimeType.startsWith('audio/')) return 'audio';
        
        return 'file';
    }

    getFileIcon(fileType) {
        const icons = {
            image: '🖼️',
            pdf: '📄',
            document: '📝',
            text: '📃',
            audio: '🎵',
            file: '📎',
        };

        return icons[fileType] || icons.file;
    }

    showFilePreview(file) {
        if (!this.elements.filePreviewArea || !this.elements.filePreviewContent) return;

        const content = this.elements.filePreviewContent;
        content.innerHTML = '';

        if (file.type === 'image') {
            // Show image preview
            const reader = new FileReader();
            reader.onload = (e) => {
                content.innerHTML = `
                    <img src="${e.target.result}" alt="${file.name}" style="max-width: 200px; max-height: 150px; border-radius: 8px;">
                    <div class="file-info">
                        <span class="file-name">${this.escapeHtml(file.name)}</span>
                        <span class="file-size">${this.formatFileSize(file.size)}</span>
                    </div>
                `;
            };
            reader.readAsDataURL(file.raw);
        } else {
            // Show file info
            content.innerHTML = `
                <span class="file-icon" style="font-size: 3rem;">${this.getFileIcon(file.type)}</span>
                <div class="file-info">
                    <span class="file-name">${this.escapeHtml(file.name)}</span>
                    <span class="file-size">${this.formatFileSize(file.size)}</span>
                </div>
            `;
        }

        this.elements.filePreviewArea.style.display = 'block';
    }

    removeFile() {
        this.state.currentFile = null;
        
        if (this.elements.filePreviewArea) {
            this.elements.filePreviewArea.style.display = 'none';
        }

        if (this.elements.filePreviewContent) {
            this.elements.filePreviewContent.innerHTML = '';
        }

        if (this.elements.sendBtn && !this.elements.messageInput?.value.trim()) {
            this.elements.sendBtn.disabled = true;
        }
    }

    formatFileSize(bytes) {
        if (bytes < 1024) return bytes + ' B';
        if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
        return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
    }

    /**
     * ================================================================
     * VOICE RECORDING
     * ================================================================
     */

    async toggleVoiceRecording() {
        if (this.state.isRecording) {
            this.stopVoiceRecording();
        } else {
            await this.startVoiceRecording();
        }
    }

    async startVoiceRecording() {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            
            this.state.mediaRecorder = new MediaRecorder(stream);
            this.state.audioChunks = [];

            this.state.mediaRecorder.ondataavailable = (event) => {
                this.state.audioChunks.push(event.data);
            };

            this.state.mediaRecorder.onstop = async () => {
                const audioBlob = new Blob(this.state.audioChunks, { type: 'audio/webm' });
                await this.handleVoiceRecording(audioBlob);
                
                // Stop all tracks
                stream.getTracks().forEach(track => track.stop());
            };

            this.state.mediaRecorder.start();
            this.state.isRecording = true;
            this.state.recordingStartTime = Date.now();

            // Show recording indicator
            if (this.elements.voiceRecordingIndicator) {
                this.elements.voiceRecordingIndicator.style.display = 'flex';
            }

            // Start timer
            this.startRecordingTimer();

        } catch (error) {
            console.error('Error starting voice recording:', error);
            alert('لم نتمكن من الوصول إلى الميكروفون. يرجى التحقق من الأذونات.');
        }
    }

    stopVoiceRecording() {
        if (this.state.mediaRecorder && this.state.isRecording) {
            this.state.mediaRecorder.stop();
            this.state.isRecording = false;

            // Hide recording indicator
            if (this.elements.voiceRecordingIndicator) {
                this.elements.voiceRecordingIndicator.style.display = 'none';
            }

            // Stop timer
            this.stopRecordingTimer();
        }
    }

    startRecordingTimer() {
        this.recordingTimerInterval = setInterval(() => {
            if (!this.state.isRecording) {
                clearInterval(this.recordingTimerInterval);
                return;
            }

            const elapsed = Date.now() - this.state.recordingStartTime;
            const seconds = Math.floor(elapsed / 1000);
            const minutes = Math.floor(seconds / 60);
            const secs = seconds % 60;

            if (this.elements.recordingTimer) {
                this.elements.recordingTimer.textContent = 
                    `${minutes}:${secs.toString().padStart(2, '0')}`;
            }

            // Auto-stop after 2 minutes
            if (seconds >= 120) {
                this.stopVoiceRecording();
            }
        }, 100);
    }

    stopRecordingTimer() {
        if (this.recordingTimerInterval) {
            clearInterval(this.recordingTimerInterval);
            this.recordingTimerInterval = null;
        }

        if (this.elements.recordingTimer) {
            this.elements.recordingTimer.textContent = '0:00';
        }
    }

    async handleVoiceRecording(audioBlob) {
        // Create file object
        const audioFile = new File([audioBlob], 'voice_recording.webm', { type: 'audio/webm' });
        
        const fileObj = {
            name: audioFile.name,
            size: audioFile.size,
            type: 'audio',
            raw: audioFile,
        };

        // Send to server for transcription
        this.showTypingIndicator();

        try {
            const response = await this.sendFileMessage('تسجيل صوتي', fileObj);
            
            this.hideTypingIndicator();

            // Add transcribed message
            if (response.transcription) {
                // Update input with transcription
                if (this.elements.messageInput) {
                    this.elements.messageInput.value = response.transcription;
                    this.handleInputChange();
                }
            } else {
                this.addAssistantMessage(response);
            }

        } catch (error) {
            console.error('Error processing voice recording:', error);
            this.hideTypingIndicator();
            this.addErrorMessage('عذراً، حدث خطأ أثناء معالجة التسجيل الصوتي.');
        }
    }

    /**
     * ================================================================
     * CAMERA CAPTURE
     * ================================================================
     */

    async captureFromCamera() {
        try {
            // Create video element
            const video = document.createElement('video');
            video.style.position = 'fixed';
            video.style.top = '50%';
            video.style.left = '50%';
            video.style.transform = 'translate(-50%, -50%)';
            video.style.zIndex = '10000';
            video.style.maxWidth = '90%';
            video.style.maxHeight = '90%';
            video.style.border = '3px solid var(--primary-color)';
            video.style.borderRadius = '12px';
            video.autoplay = true;
            document.body.appendChild(video);

            // Create overlay
            const overlay = document.createElement('div');
            overlay.style.position = 'fixed';
            overlay.style.top = '0';
            overlay.style.left = '0';
            overlay.style.width = '100%';
            overlay.style.height = '100%';
            overlay.style.background = 'rgba(0, 0, 0, 0.8)';
            overlay.style.zIndex = '9999';
            document.body.appendChild(overlay);

            // Create capture button
            const captureBtn = document.createElement('button');
            captureBtn.textContent = '📸 التقاط';
            captureBtn.style.position = 'fixed';
            captureBtn.style.bottom = '20px';
            captureBtn.style.left = '50%';
            captureBtn.style.transform = 'translateX(-50%)';
            captureBtn.style.zIndex = '10001';
            captureBtn.style.padding = '16px 32px';
            captureBtn.style.background = 'var(--primary-gradient)';
            captureBtn.style.border = 'none';
            captureBtn.style.borderRadius = '12px';
            captureBtn.style.color = 'white';
            captureBtn.style.fontSize = '1.1rem';
            captureBtn.style.fontWeight = '600';
            captureBtn.style.cursor = 'pointer';
            document.body.appendChild(captureBtn);

            // Get camera stream
            const stream = await navigator.mediaDevices.getUserMedia({ 
                video: { facingMode: 'environment' } 
            });
            video.srcObject = stream;

            // Capture on button click
            captureBtn.onclick = () => {
                // Create canvas
                const canvas = document.createElement('canvas');
                canvas.width = video.videoWidth;
                canvas.height = video.videoHeight;
                const ctx = canvas.getContext('2d');
                ctx.drawImage(video, 0, 0);

                // Convert to blob
                canvas.toBlob((blob) => {
                    const file = new File([blob], 'camera_capture.jpg', { type: 'image/jpeg' });
                    
                    const fileObj = {
                        name: file.name,
                        size: file.size,
                        type: 'image',
                        raw: file,
                    };

                    this.showFilePreview(fileObj);
                    this.state.currentFile = fileObj;

                    if (this.elements.sendBtn) {
                        this.elements.sendBtn.disabled = false;
                    }

                    // Cleanup
                    stream.getTracks().forEach(track => track.stop());
                    document.body.removeChild(video);
                    document.body.removeChild(overlay);
                    document.body.removeChild(captureBtn);
                }, 'image/jpeg');
            };

            // Close on overlay click
            overlay.onclick = () => {
                stream.getTracks().forEach(track => track.stop());
                document.body.removeChild(video);
                document.body.removeChild(overlay);
                document.body.removeChild(captureBtn);
            };

        } catch (error) {
            console.error('Error accessing camera:', error);
            alert('لم نتمكن من الوصول إلى الكاميرا. يرجى التحقق من الأذونات.');
        }
    }

    /**
     * ================================================================
     * CONVERSATION MANAGEMENT
     * ================================================================
     */

    loadConversationHistory() {
        // Load from localStorage or API
        const saved = localStorage.getItem('ai_conversations');
        if (saved) {
            try {
                const conversations = JSON.parse(saved);
                this.renderConversations(conversations);
            } catch (error) {
                console.error('Error loading conversations:', error);
            }
        }
    }

    renderConversations(conversations) {
        // Implementation for rendering conversation list
        // This would populate the sidebar with past conversations
    }

    searchConversations(query) {
        // Implementation for searching conversations
        console.log('Searching conversations:', query);
    }

    startNewConversation() {
        // Clear current messages
        if (this.elements.messagesContainer) {
            // Keep only welcome message
            const welcomeMsg = this.elements.messagesContainer.querySelector('.welcome-message');
            this.elements.messagesContainer.innerHTML = '';
            if (welcomeMsg) {
                this.elements.messagesContainer.appendChild(welcomeMsg);
            }
        }

        // Generate new conversation ID
        this.state.conversationId = this.generateConversationId();
        this.state.messages = [];

        // Focus input
        this.elements.messageInput?.focus();

        console.log('Started new conversation:', this.state.conversationId);
    }

    clearCurrentChat() {
        if (confirm('هل أنت متأكد من حذف المحادثة الحالية؟')) {
            this.startNewConversation();
        }
    }

    /**
     * ================================================================
     * SETTINGS
     * ================================================================
     */

    loadSettings() {
        const saved = localStorage.getItem('ai_settings');
        if (saved) {
            try {
                return JSON.parse(saved);
            } catch (error) {
                console.error('Error loading settings:', error);
            }
        }

        return {
            soundEnabled: true,
            notificationsEnabled: true,
            autoScrollEnabled: true,
            fontSize: 'medium',
            language: 'ar',
        };
    }

    saveSettings() {
        try {
            localStorage.setItem('ai_settings', JSON.stringify(this.state.settings));
        } catch (error) {
            console.error('Error saving settings:', error);
        }
    }

    openSettings() {
        if (this.elements.settingsPanel) {
            this.elements.settingsPanel.style.display = 'block';

            // Load current settings
            document.getElementById('soundEnabled').checked = this.config.soundEnabled;
            document.getElementById('notificationsEnabled').checked = this.config.notificationsEnabled;
            document.getElementById('autoScrollEnabled').checked = this.config.autoScroll;
        }
    }

    closeSettings() {
        if (this.elements.settingsPanel) {
            this.elements.settingsPanel.style.display = 'none';

            // Save settings
            this.config.soundEnabled = document.getElementById('soundEnabled').checked;
            this.config.notificationsEnabled = document.getElementById('notificationsEnabled').checked;
            this.config.autoScroll = document.getElementById('autoScrollEnabled').checked;

            this.saveSettings();
        }
    }

    /**
     * ================================================================
     * UTILITY FUNCTIONS
     * ================================================================
     */

    generateConversationId() {
        return 'conv_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
    }

    getCsrfToken() {
        // Try meta tag
        const metaTag = document.querySelector('meta[name="csrf-token"]');
        if (metaTag) {
            return metaTag.getAttribute('content');
        }

        // Try form input
        const formInput = document.querySelector('[name=csrfmiddlewaretoken]');
        if (formInput) {
            return formInput.value;
        }

        // Try cookie
        const cookies = document.cookie.split(';');
        for (let cookie of cookies) {
            const [name, value] = cookie.trim().split('=');
            if (name === 'csrftoken') {
                return decodeURIComponent(value);
            }
        }

        console.warn('CSRF token not found');
        return '';
    }

    getCurrentTime() {
        const now = new Date();
        return now.toLocaleTimeString('ar-IQ', { 
            hour: '2-digit', 
            minute: '2-digit' 
        });
    }

    scrollToBottom(smooth = true) {
        if (!this.elements.messagesContainer) return;

        const scrollOptions = {
            top: this.elements.messagesContainer.scrollHeight,
            behavior: smooth ? 'smooth' : 'auto',
        };

        this.elements.messagesContainer.scrollTo(scrollOptions);
    }

    toggleFullscreen() {
        if (!document.fullscreenElement) {
            document.documentElement.requestFullscreen();
        } else {
            document.exitFullscreen();
        }
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    playNotificationSound() {
        // Simple notification sound using Web Audio API
        try {
            const audioContext = new (window.AudioContext || window.webkitAudioContext)();
            const oscillator = audioContext.createOscillator();
            const gainNode = audioContext.createGain();

            oscillator.connect(gainNode);
            gainNode.connect(audioContext.destination);

            oscillator.frequency.value = 800;
            oscillator.type = 'sine';

            gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
            gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.1);

            oscillator.start(audioContext.currentTime);
            oscillator.stop(audioContext.currentTime + 0.1);
        } catch (error) {
            // Silently fail if audio not supported
            console.debug('Audio notification not supported');
        }
    }
}

// Make it available globally
window.DalalAIAssistant = DalalAIAssistant;
