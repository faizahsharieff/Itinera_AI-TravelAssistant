document.addEventListener('DOMContentLoaded', () => {
    const chatHistory = document.getElementById('chat-history');
    const chatInput = document.getElementById('chat-input');
    const sendBtn = document.getElementById('send-btn');
    const emailModal = document.getElementById('email-modal');
    const cancelBtn = document.getElementById('cancel-btn');
    const approveBtn = document.getElementById('approve-btn');
    const modalItineraryPreview = document.getElementById('modal-itinerary-preview');
    const userEmailInput = document.getElementById('user-email');

    let currentItinerary = "";

    function getPreferences() {
        return {
            origin: document.getElementById('origin').value,
            destination: document.getElementById('destination').value,
            budget: document.getElementById('budget').value,
            duration: document.getElementById('duration').value,
            interests: document.getElementById('interests').value
        };
    }

    function addMessage(content, isUser = false) {
        const msgDiv = document.createElement('div');
        msgDiv.classList.add('message');
        msgDiv.classList.add(isUser ? 'user-message' : 'ai-message');
        msgDiv.innerHTML = content;
        chatHistory.appendChild(msgDiv);
        chatHistory.scrollTop = chatHistory.scrollHeight;
    }

    function showTypingIndicator() {
        const typingDiv = document.createElement('div');
        typingDiv.classList.add('typing-indicator');
        typingDiv.id = 'typing-indicator';
        typingDiv.innerHTML = '<div class="dot"></div><div class="dot"></div><div class="dot"></div>';
        chatHistory.appendChild(typingDiv);
        chatHistory.scrollTop = chatHistory.scrollHeight;
    }

    function removeTypingIndicator() {
        const indicator = document.getElementById('typing-indicator');
        if (indicator) {
            indicator.remove();
        }
    }

    async function sendMessage() {
        const message = chatInput.value.trim();
        if (!message) return;

        addMessage(message, true);
        chatInput.value = '';
        
        showTypingIndicator();

        try {
            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    message: message,
                    preferences: getPreferences()
                })
            });

            const data = await response.json();
            removeTypingIndicator();

            if (data.type === 'itinerary') {
                currentItinerary = data.content; // HTML
                const formattedContent = `
                    <p>I've crafted an itinerary for you based on your preferences:</p>
                    <div class="itinerary-card" style="line-height: 1.6;">
                        ${data.content}
                        <button class="primary-btn send-email-btn" onclick="window.openEmailModal()">Save or Email Itinerary</button>
                    </div>
                `;
                addMessage(formattedContent, false);
            } else {
                addMessage(data.content, false);
            }

        } catch (error) {
            removeTypingIndicator();
            addMessage("Oops, something went wrong connecting to my brain. Please try again later.", false);
        }
    }

    sendBtn.addEventListener('click', sendMessage);
    chatInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            sendMessage();
        }
    });

    document.getElementById('update-prefs').addEventListener('click', () => {
        const prefs = getPreferences();
        addMessage(`*Preferences Updated: Traveling from ${prefs.origin} to ${prefs.destination} on a ${prefs.budget} budget.*`, true);
        setTimeout(() => {
            addMessage(`Got it! I've updated your preferences. Let me know when you want me to generate the itinerary!`, false);
        }, 500);
    });

    // Modal Logic for Human-in-the-loop email sending
    window.openEmailModal = () => {
        modalItineraryPreview.innerHTML = currentItinerary;
        emailModal.classList.remove('hidden');
    };

    cancelBtn.addEventListener('click', () => {
        emailModal.classList.add('hidden');
    });

    approveBtn.addEventListener('click', async () => {
        const email = userEmailInput.value;
        if (!email) {
            alert("Please enter a valid email.");
            return;
        }

        approveBtn.textContent = 'Sending...';
        approveBtn.disabled = true;

        try {
            const response = await fetch('/api/send_email', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    email: email,
                    itinerary: currentItinerary
                })
            });
            const data = await response.json();
            
            emailModal.classList.add('hidden');
            addMessage(`✅ ${data.message}`, false);
        } catch (error) {
            alert("Failed to send email.");
        } finally {
            approveBtn.textContent = 'Approve & Send';
            approveBtn.disabled = false;
        }
    });

    // Download PDF Logic
    document.getElementById('download-pdf-btn').addEventListener('click', () => {
        const element = document.getElementById('modal-itinerary-preview');
        const opt = {
            margin:       10,
            filename:     'travel_itinerary.pdf',
            image:        { type: 'jpeg', quality: 0.98 },
            html2canvas:  { scale: 2 },
            jsPDF:        { unit: 'mm', format: 'a4', orientation: 'portrait' }
        };
        html2pdf().set(opt).from(element).save();
    });

    // Download DOC Logic
    document.getElementById('download-doc-btn').addEventListener('click', () => {
        const header = "<html xmlns:o='urn:schemas-microsoft-com:office:office' xmlns:w='urn:schemas-microsoft-com:office:word' xmlns='http://www.w3.org/TR/REC-html40'><head><meta charset='utf-8'><title>Itinerary</title></head><body>";
        const footer = "</body></html>";
        const sourceHTML = header + document.getElementById('modal-itinerary-preview').innerHTML + footer;
        
        const source = 'data:application/vnd.ms-word;charset=utf-8,' + encodeURIComponent(sourceHTML);
        const fileDownload = document.createElement("a");
        document.body.appendChild(fileDownload);
        fileDownload.href = source;
        fileDownload.download = 'travel_itinerary.doc';
        fileDownload.click();
        document.body.removeChild(fileDownload);
    });
});
