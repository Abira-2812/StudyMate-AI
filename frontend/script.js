const API_URL = "http://127.0.0.1:8000";

const chatArea = document.getElementById("chatArea");
const welcomeScreen = document.getElementById("welcomeScreen");
const messageInput = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");
const voiceBtn = document.getElementById("voiceBtn");
const newChatBtn = document.getElementById("newChatBtn");

let isLoading = false;
let mediaRecorder = null;
let audioChunks = [];
// Convert AI Markdown into safe, formatted HTML
function renderAssistantMessage(element, text) {
    if (window.marked && window.DOMPurify) {
        const html = marked.parse(text);
        element.innerHTML = DOMPurify.sanitize(html);
    } else {
        element.textContent = text;
    }
}

// Add message to chat
function addMessage(text, sender) {
    const messageDiv = document.createElement("div");
    messageDiv.className = `message ${sender}`;

    const content = document.createElement("div");
    content.className = "message-content";

    // Safe text display
    if (sender === "assistant") {
    renderAssistantMessage(content, text);
    } else {
    content.textContent = text;
    }

    messageDiv.appendChild(content);
    chatArea.appendChild(messageDiv);

    chatArea.scrollTop = chatArea.scrollHeight;

    return messageDiv;
}

// Show loading message
function showLoading() {
    const loading = addMessage("StudyMate AI is thinking...", "assistant");
    return loading;
}

// Voice Output using Browser Speech Synthesis

function speakResponse(text, button) {
    if (!("speechSynthesis" in window)) {
        alert("Voice output is not supported.");
        return;
    }

    // If this button is already playing, stop speech
    if (button.dataset.playing === "true") {
        window.speechSynthesis.cancel();
        button.dataset.playing = "false";
        button.textContent = "🔊";
        return;
    }

    // Stop any previous speech
    window.speechSynthesis.cancel();

    // Reset other speaker buttons
    document.querySelectorAll(".speaker-btn").forEach(btn => {
        btn.dataset.playing = "false";
        btn.textContent = "🔊";
    });

    const utterance = new SpeechSynthesisUtterance(text);

    utterance.rate = 1;
    utterance.pitch = 1;
    utterance.volume = 1;

    button.dataset.playing = "true";
    button.textContent = "⏹️";

    utterance.onend = () => {
        button.dataset.playing = "false";
        button.textContent = "🔊";
    };

    utterance.onerror = () => {
        button.dataset.playing = "false";
        button.textContent = "🔊";
    };

    window.speechSynthesis.speak(utterance);
}


// Add speaker button to AI response
function addSpeakerButton(messageElement) {
    const content = messageElement.querySelector(".message-content");

    const speakerBtn = document.createElement("button");

    speakerBtn.className = "speaker-btn";
    speakerBtn.textContent = "🔊";
    speakerBtn.title = "Listen to AI response";

    speakerBtn.addEventListener("click", () => {
        speakResponse(content.innerText, speakerBtn);
    });

    messageElement.appendChild(speakerBtn);
}
// ================================
// OPENSTREETMAP MAP FUNCTION
// ================================

let osmLeafletMap = null;

async function showOSMMap(location, category) {

    const mapPanel = document.getElementById("osmMapPanel");
    const mapTitle = document.getElementById("osmMapTitle");
    const resultsContainer = document.getElementById("osmResults");

    mapPanel.hidden = false;
    mapTitle.textContent = `Nearby ${category}s around ${location}`;
    resultsContainer.textContent = "Loading nearby places...";

    try {
        const response = await fetch(
            `${API_URL}/osm/nearby?location=${encodeURIComponent(location)}&category=${encodeURIComponent(category)}`
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "OSM search failed.");
        }

        if (!window.L) {
            throw new Error("Leaflet map library is not loaded.");
        }

        resultsContainer.innerHTML = "";

        if (osmLeafletMap) {
            osmLeafletMap.remove();
            osmLeafletMap = null;
        }

        osmLeafletMap = L.map("osmMap").setView(
            [data.center.latitude, data.center.longitude],
            14
        );

        L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
            attribution: "&copy; OpenStreetMap contributors",
            maxZoom: 19
        }).addTo(osmLeafletMap);

        data.results.forEach((place, index) => {

            const marker = L.marker([
                place.latitude,
                place.longitude
            ]).addTo(osmLeafletMap);

            marker.bindPopup(`<strong>${place.name}</strong>`);

            const item = document.createElement("div");
            item.className = "osm-result-item";

            const name = document.createElement("strong");
            name.textContent = `${index + 1}. ${place.name}`;

            const link = document.createElement("a");
            link.href = place.map_url;
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            link.textContent = "Open in OpenStreetMap";

            item.appendChild(name);
            item.appendChild(document.createElement("br"));
            item.appendChild(link);

            resultsContainer.appendChild(item);
        });
                setTimeout(() => {
            osmLeafletMap.invalidateSize();
        }, 200);

    
        chatArea.scrollTop = chatArea.scrollHeight;

    } catch (error) {
        resultsContainer.textContent = "Map error: " + error.message;
    }
}
// ================================
// DETECT OSM REQUEST
// ================================

function detectOSMRequest(message) {

    const text = message.toLowerCase();

    const categories = {
        hospital: /\bhospitals?\b/,
        school: /\bschools?\b/,
        restaurant: /\brestaurants?\b/,
        park: /\bparks?\b/
    };

    let category = null;

    for (const [name, pattern] of Object.entries(categories)) {
        if (pattern.test(text)) {
            category = name;
            break;
        }
    }

    if (!category) return null;

    const locationPatterns = [
        /(?:near|around|in|at)\s+(.+?)(?:\s+please)?$/i,
        /(.+?)\s+(?:mein|main)\s+(?:nearby\s+)?(?:hospitals?|schools?|restaurants?|parks?)\b/i
    ];

    let location = null;

    for (const pattern of locationPatterns) {
        const match = message.match(pattern);

        if (match && match[1]) {
            location = match[1].trim();
            break;
        }
    }

    if (!location) return null;

    location = location
        .replace(/^(show|find|search|nearby)\s+/i, "")
        .trim();

    if (!location) return null;

    return { location, category };
}
// Send message to backend
async function sendMessage(text) {
    if (!text.trim() || isLoading) return;

    if (welcomeScreen) {
        welcomeScreen.remove();
    }

    addMessage(text, "user");

    messageInput.value = "";
    messageInput.style.height = "auto";

    isLoading = true;
    sendBtn.disabled = true;

    const loadingMessage = showLoading();

    try {
        const response = await fetch(`${API_URL}/chat`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            
              body: JSON.stringify({
               message: text,
               instructions: JSON.parse(
              localStorage.getItem("studyMateSettings") || "{}"
              ).instructions || "",
             language: JSON.parse(
              localStorage.getItem("studyMateSettings") || "{}"
             ).language || "English",
               style: JSON.parse(
               localStorage.getItem("studyMateSettings") || "{}"
                 ).style || "Simple",
              length: JSON.parse(
            localStorage.getItem("studyMateSettings") || "{}"
            ).length || "Medium"
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Something went wrong.");
        }

      const messageContent = loadingMessage.querySelector(".message-content");

renderAssistantMessage(
    messageContent,
    data.reply || "No response received."
);

// Check if user requested nearby places
const osmRequest = detectOSMRequest(text);

if (osmRequest) {
    await showOSMMap(
        osmRequest.location,
        osmRequest.category
    );
}
// Display generated image inside chat
if (data.image_url) {
    const image = document.createElement("img");

    image.src = `${API_URL}${data.image_url}?t=${Date.now()}`;
    image.alt = "Generated image";
    image.className = "generated-image";

    messageContent.appendChild(image);
}

addSpeakerButton(loadingMessage);
    } catch (error) {
        loadingMessage.querySelector(".message-content").textContent =
            "Error: " + error.message;

    } finally {
        isLoading = false;
        sendBtn.disabled = false;
        messageInput.focus();
        chatArea.scrollTop = chatArea.scrollHeight;
    }
}

// Send button
sendBtn.addEventListener("click", () => {
    sendMessage(messageInput.value);
});

// Enter key to send
messageInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendMessage(messageInput.value);
    }
});

// Auto-resize input
messageInput.addEventListener("input", () => {
    messageInput.style.height = "auto";
    messageInput.style.height =
        Math.min(messageInput.scrollHeight, 140) + "px";
});

// Suggestion cards
document.querySelectorAll(".suggestion-card").forEach(card => {
    card.addEventListener("click", () => {
        const prompt = card.dataset.prompt;
        sendMessage(prompt);
    });
});

// New chat
newChatBtn.addEventListener("click", () => {
    chatArea.innerHTML = "";

    const welcome = document.createElement("div");
    welcome.className = "welcome-screen";
    welcome.id = "welcomeScreen";

    welcome.innerHTML = `
        <div class="welcome-icon">🎓</div>
        <h1>Welcome to <span>StudyMate AI</span></h1>
        <p>Your personal AI study assistant.
        Ask questions, explore ideas and learn something new.</p>
    `;

    chatArea.appendChild(welcome);
});

// Voice recording
voiceBtn.addEventListener("click", async () => {
    if (mediaRecorder && mediaRecorder.state === "recording") {
        mediaRecorder.stop();
        voiceBtn.textContent = "🎙️";
        return;
    }

    try {
        const stream = await navigator.mediaDevices.getUserMedia({
            audio: true
        });

        audioChunks = [];

        const mimeType = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
            ? "audio/webm;codecs=opus"
            : "audio/webm";

        mediaRecorder = new MediaRecorder(stream, {
            mimeType
        });

        mediaRecorder.ondataavailable = event => {
            if (event.data.size > 0) {
                audioChunks.push(event.data);
            }
        };

        mediaRecorder.onstop = async () => {
            const audioBlob = new Blob(audioChunks, {
                type: mimeType
            });

            stream.getTracks().forEach(track => track.stop());

            await uploadAudio(audioBlob);
        };

        mediaRecorder.start();
        voiceBtn.textContent = "⏹️";

    } catch (error) {
        alert("Microphone access failed: " + error.message);
    }
});

// Upload recording to Whisper backend
async function uploadAudio(audioBlob) {
    if (welcomeScreen) {
        welcomeScreen.remove();
    }

    const loading = addMessage("Transcribing your voice...", "assistant");

    try {
        const formData = new FormData();

        formData.append("file", audioBlob, "recording.webm");

        const response = await fetch(`${API_URL}/voice`, {
            method: "POST",
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Voice transcription failed.");
        }

        loading.querySelector(".message-content").textContent =
            "You said: " + data.transcript;

        // Send transcribed speech to AI
        if (data.transcript) {
            await sendMessage(data.transcript);
        }

    } catch (error) {
        loading.querySelector(".message-content").textContent =
            "Voice error: " + error.message;
    }
}

console.log("StudyMate AI frontend loaded successfully!");

// =====================================
// SIDEBAR TOOL BUTTONS
// =====================================

const toolButtons = {
    aiChat: document.getElementById("aiChatBtn"),
    webSearch: document.getElementById("webSearchBtn"),
    calculator: document.getElementById("calculatorBtn"),
    imageGenerator: document.getElementById("imageGeneratorBtn"),
    voiceAssistant: document.getElementById("voiceAssistantBtn")
};

function selectTool(button, placeholder, prefix = "") {
    // Update active sidebar button
    document.querySelectorAll(".feature-item").forEach(item => {
        item.classList.remove("active");
    });

    button.classList.add("active");

    // Update input placeholder
    messageInput.placeholder = placeholder;

    // Add tool prompt if provided
    if (prefix) {
        messageInput.value = prefix;
    } else {
        messageInput.value = "";
    }

    messageInput.focus();
}

// AI Chat
toolButtons.aiChat.addEventListener("click", () => {
    selectTool(
        toolButtons.aiChat,
        "Ask StudyMate AI anything..."
    );
});

// Web Search
toolButtons.webSearch.addEventListener("click", () => {
    selectTool(
        toolButtons.webSearch,
        "What would you like to search?",
        "Search the web for: "
    );
});

// Calculator
toolButtons.calculator.addEventListener("click", () => {
    selectTool(
        toolButtons.calculator,
        "Enter a calculation...",
        "Calculate: "
    );
});

// Image Generator
toolButtons.imageGenerator.addEventListener("click", () => {
    selectTool(
        toolButtons.imageGenerator,
        "Describe the image you want to create...",
        "Generate an image of: "
    );
});

// Voice Assistant
toolButtons.voiceAssistant.addEventListener("click", () => {
    selectTool(
        toolButtons.voiceAssistant,
        "Speak after starting voice recording..."
    );

    voiceBtn.click();
});

// =====================================
// STUDYMATE SETTINGS
// =====================================

const settingsBtn = document.getElementById("settingsBtn");
const settingsOverlay = document.getElementById("settingsOverlay");
const closeSettingsBtn = document.getElementById("closeSettingsBtn");
const saveSettingsBtn = document.getElementById("saveSettingsBtn");

const customInstructions = document.getElementById("customInstructions");
const preferredLanguage = document.getElementById("preferredLanguage");
const responseStyle = document.getElementById("responseStyle");
const answerLength = document.getElementById("answerLength");
const appearance = document.getElementById("appearance");

// Open Settings
settingsBtn.addEventListener("click", () => {
    settingsOverlay.classList.add("show");
});

// Close Settings
closeSettingsBtn.addEventListener("click", () => {
    settingsOverlay.classList.remove("show");
});

// Close when clicking outside panel
settingsOverlay.addEventListener("click", (event) => {
    if (event.target === settingsOverlay) {
        settingsOverlay.classList.remove("show");
    }
});

// Theme function

function applyTheme(theme) {
    document.documentElement.setAttribute(
        "data-theme",
        theme.toLowerCase()
    );

    if (theme === "Light") {
        document.documentElement.style.setProperty("--bg", "#f5f7fb");
        document.documentElement.style.setProperty("--sidebar", "#ffffff");
        document.documentElement.style.setProperty("--panel", "#ffffff");
        document.documentElement.style.setProperty("--border", "#e2e8f0");
        document.documentElement.style.setProperty("--text", "#1e293b");
        document.documentElement.style.setProperty("--muted", "#64748b");
        document.body.style.color = "#1e293b";
    } else {
        document.documentElement.style.setProperty("--bg", "#171717");
        document.documentElement.style.setProperty("--sidebar", "#1b1b1b");
        document.documentElement.style.setProperty("--panel", "#202020");
        document.documentElement.style.setProperty("--border", "#343434");
        document.documentElement.style.setProperty("--text", "#ececec");
        document.documentElement.style.setProperty("--muted", "#a1a1aa");
        document.body.style.color = "#ececec";
    }
}


// Load saved settings
function loadSettings() {
    const saved = JSON.parse(localStorage.getItem("studyMateSettings") || "{}");

    customInstructions.value = saved.instructions || "";
    preferredLanguage.value = saved.language || "English";
    responseStyle.value = saved.style || "Simple";
    answerLength.value = saved.length || "Medium";
    appearance.value = saved.theme || "Dark";

    applyTheme(appearance.value);
}

// Save settings
saveSettingsBtn.addEventListener("click", () => {

    const settings = {
        instructions: customInstructions.value,
        language: preferredLanguage.value,
        style: responseStyle.value,
        length: answerLength.value,
        theme: appearance.value
    };

    localStorage.setItem("studyMateSettings", JSON.stringify(settings));

    applyTheme(appearance.value);

    alert("Your preferences have been saved!");

    settingsOverlay.classList.remove("show");
});

// Load settings when page starts
loadSettings();

console.log("StudyMate Settings loaded successfully!");


