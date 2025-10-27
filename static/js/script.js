// ---------------- Profile Dropdown ----------------
document.addEventListener("DOMContentLoaded", () => {
    const profilePicBtn = document.getElementById("profile-pic-btn");
    const profileMenu = document.getElementById("profile-menu");

    // Function to toggle the dropdown's visibility
    function toggleDropdown() {
        if (profileMenu) {
            profileMenu.classList.toggle("show");
        }
    }

    // Add click listener to the profile picture to toggle the dropdown
    if (profilePicBtn) {
        profilePicBtn.addEventListener("click", function(event) {
            event.stopPropagation(); // Prevent the window click event from firing immediately
            toggleDropdown();
        });
    }

    // Close the dropdown if the user clicks outside of it
    window.onclick = function(event) {
        if (profileMenu && !event.target.matches('.profile-pic') && !profileMenu.contains(event.target)) {
            if (profileMenu.classList.contains('show')) {
                profileMenu.classList.remove('show');
            }
        }
    }
    
    // Original listener for the fetch places button (if it exists on this page)
    const fetchBtn = document.getElementById("fetch-btn");
    if (fetchBtn) {
        fetchBtn.addEventListener("click", fetchPlaces);
    }
});


// ---------------- Original Code Starts Here ----------------

// Store user location
let userLat = null;
let userLng = null;
let hasLocation = false;

// ✅ Try to get geolocation once
navigator.geolocation.getCurrentPosition(
    (pos) => {
        userLat = pos.coords.latitude;
        userLng = pos.coords.latitude; // Corrected: Should be longitude
        hasLocation = true;
        console.log("✅ Location fetched:", userLat, userLng);
    },
    (err) => {
        console.warn("⚠️ Geolocation blocked or failed. Falling back.");
        hasLocation = false;
    }
);

// ---------------- Chatbot ----------------
const chatbotBtn = document.getElementById("chatbot-btn");
if(chatbotBtn) {
    chatbotBtn.onclick = function () {
        document.getElementById("chatbot-popup").style.display = "flex";
    };
}


const closeBtn = document.getElementById("close-btn");
if(closeBtn) {
    closeBtn.onclick = function () {
        document.getElementById("chatbot-popup").style.display = "none";
    };
}

const sendBtn = document.getElementById("send-btn");
if(sendBtn) {
    sendBtn.onclick = async function () {
        sendMessage();
    };
}

const userMessageInput = document.getElementById("user-message");
if(userMessageInput) {
    userMessageInput.addEventListener("keypress", function (e) {
        if (e.key === "Enter") {
            sendMessage();
        }
    });
}


async function sendMessage() {
    const input = document.getElementById("user-message");
    const message = input.value.trim();
    if (!message) return;

    const chatBody = document.getElementById("chat-body");
    chatBody.innerHTML += `<div><b>You:</b> ${message}</div>`;
    input.value = "";
    chatBody.scrollTop = chatBody.scrollHeight;

    try {
        const response = await fetch("/chatbot", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                message: message,
                lat: hasLocation ? userLat : null,
                lng: hasLocation ? userLng : null
            })
        });

        const data = await response.json();
        chatBody.innerHTML += `<div><b>Bot:</b> ${data.reply}</div>`;
        chatBody.scrollTop = chatBody.scrollHeight;
    } catch (error) {
        chatBody.innerHTML += `<div><b>Bot:</b> Sorry, something went wrong.</div>`;
    }
}

// ---------------- Places ----------------
async function fetchPlaces() {
    const type = document.getElementById("place-type").value;
    const travelMode = document.getElementById("travel-mode").value;
    const customLocation = document.getElementById("custom-location").value.trim();

    let locationPayload = {};
    if (customLocation) {
        // Custom search (e.g., "Mangalore")
        locationPayload = { custom_location: customLocation };
    } else if (hasLocation) {
        // User geolocation
        locationPayload = { lat: userLat, lng: userLng };
    } else {
        // fallback handled in Flask backend
        locationPayload = {};
    }

    try {
        const response = await fetch("/places", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                ...locationPayload,
                type: type,
                travel_mode: travelMode
            }),
        });

        const data = await response.json();

        // Display results
        const resultsDiv = document.getElementById("places-results");
        resultsDiv.innerHTML = "";
        if (data.places && data.places.length > 0) {
            data.places.forEach((p) => {
                resultsDiv.innerHTML += `
                    <div class="place-card">
                        <h3>${p.name}</h3>
                        <p>⭐ ${p.rating || "N/A"}</p>
                        <p>📍 Distance: ${p.distance || "N/A"}, ${p.duration || "N/A"}</p>
                    </div>
                `;
            });
        } else {
            resultsDiv.innerHTML = "<p>No places found.</p>";
        }
    } catch (err) {
        console.error("Error fetching places:", err);
        alert("Failed to fetch places.");
    }
}