// Navigation and Section Management
function showSection(sectionName, event) {
    // Prevent default anchor behavior
    if (event) {
        event.preventDefault();
    }
    
    console.log('showSection called with:', sectionName);
    
    // Hide all sections
    const sections = document.querySelectorAll('.content-section');
    sections.forEach(section => section.classList.remove('active'));
    
    // Show selected section
    const targetSection = document.getElementById(sectionName + '-section');
    if (targetSection) {
        targetSection.classList.add('active');
        console.log('Showing section:', sectionName + '-section');
    } else {
        console.error('Section not found:', sectionName + '-section');
    }
    
    // Update active menu item
    const menuItems = document.querySelectorAll('.menu-item');
    menuItems.forEach(item => {
        item.classList.remove('active');
        if (item.getAttribute('href') === '#' + sectionName) {
            item.classList.add('active');
        }
    });
    
    // Scroll to top
    window.scrollTo(0, 0);
}

function getCurrentUser() {
    try {
        const currentUser = JSON.parse(localStorage.getItem('medicareCurrentUser') || '{}');
        return currentUser && typeof currentUser === 'object' ? currentUser : {};
    } catch (err) {
        return {};
    }
}

function getDisplayName(user) {
    if (user.fullName && user.fullName.trim()) {
        return user.fullName.trim();
    }

    const joined = `${user.firstName || ''} ${user.lastName || ''}`.trim();
    if (joined) return joined;

    if (user.email && user.email.includes('@')) {
        return user.email.split('@')[0];
    }

    return 'User';
}

function updateProfileUI() {
    const user = getCurrentUser();
    const displayName = getDisplayName(user);
    const avatarUrl = `https://ui-avatars.com/api/?name=${encodeURIComponent(displayName)}&background=667eea&color=fff`;

    const topUserName = document.getElementById('topUserName');
    const topUserAvatar = document.getElementById('topUserAvatar');
    const profileName = document.getElementById('profileName');
    const profileEmail = document.getElementById('profileEmail');
    const profilePhone = document.getElementById('profilePhone');
    const profileAge = document.getElementById('profileAge');
    const profileGender = document.getElementById('profileGender');
    const profileAvatar = document.getElementById('profileAvatar');

    if (topUserName) topUserName.textContent = displayName;
    if (topUserAvatar) topUserAvatar.src = avatarUrl;

    if (profileName) profileName.textContent = displayName;
    if (profileEmail) profileEmail.textContent = user.email || '-';
    if (profilePhone) profilePhone.textContent = user.phone || '-';
    if (profileAge) profileAge.textContent = user.age || '-';
    if (profileGender) {
        const gender = user.gender || '-';
        profileGender.textContent = gender === '-' ? '-' : `${gender.charAt(0).toUpperCase()}${gender.slice(1)}`;
    }
    if (profileAvatar) profileAvatar.src = `${avatarUrl}&size=96`;
}

document.addEventListener('DOMContentLoaded', function() {
    updateProfileUI();

    const menuItems = document.querySelectorAll('.menu-item');
    const sections = document.querySelectorAll('.content-section');
    
    // Section navigation
    menuItems.forEach(item => {
        item.addEventListener('click', function(e) {
            e.preventDefault();
            const sectionFromData = this.getAttribute('data-section');
            const href = this.getAttribute('href') || '';
            const sectionFromHref = href.startsWith('#') ? href.slice(1) : null;
            const sectionId = sectionFromData || sectionFromHref;

            if (!sectionId) {
                return;
            }
            
            // Update active menu item
            menuItems.forEach(mi => mi.classList.remove('active'));
            this.classList.add('active');
            
            // Update active section
            sections.forEach(s => s.classList.remove('active'));
            const sectionEl = document.getElementById(sectionId + '-section') || document.getElementById(sectionId);
            if (sectionEl) {
                sectionEl.classList.add('active');
            }
        });
    });
    
    // Chat functionality
    setupChat();
    
    // Quick action chips
    setupQuickActions();
    
    // Doctor search
    setupDoctorSearch();

    // Medicines symptom filter
    setupMedicinesFilter();
});

// Chat Setup
let chatInputGlobal, chatMessagesGlobal;

function setupChat() {
    chatInputGlobal = document.getElementById('chatInput');
    const sendBtn = document.getElementById('sendBtn');
    chatMessagesGlobal = document.getElementById('chatMessages');
    
    if (sendBtn) {
        sendBtn.addEventListener('click', sendMessage);
    }
    if (chatInputGlobal) {
        chatInputGlobal.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                sendMessage();
            }
        });
    }
}

// Global sendMessage function
function sendMessage() {
    const chatInput = chatInputGlobal || document.getElementById('chatInput');
    const chatMessages = chatMessagesGlobal || document.getElementById('chatMessages');
    
    if (!chatInput) return;
    
    const message = chatInput.value.trim();
    if (!message) return;
    
    // Add user message
    addMessage(message, 'user');
    chatInput.value = '';
    
    // Show typing indicator
    showTypingIndicator();
    
    // Send to AI chatbot endpoint
    fetch('/chat', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ query: message })
    })
    .then(response => response.json())
    .then(data => {
        removeTypingIndicator();
        
        // Display AI response directly
        let responseText = data.response || "I'm here to help! Could you tell me more about your symptoms?";
        
        addMessage(responseText, 'bot');
    })
    .catch(error => {
        removeTypingIndicator();
        addMessage('Sorry, I encountered an error. Please try again.', 'bot');
        console.error('Error:', error);
    });
}

// Global sendQuick function for quick action chips
function sendQuick(message) {
    const chatInput = chatInputGlobal || document.getElementById('chatInput');
    if (chatInput) {
        chatInput.value = message;
        sendMessage();
    }
}

// Global handleKeyPress function
function handleKeyPress(event) {
    if (event.key === 'Enter') {
        sendMessage();
    }
}

function addMessage(text, type) {
    const chatMessages = chatMessagesGlobal || document.getElementById('chatMessages');
    if (!chatMessages) return;
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}`;
    
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.innerHTML = type === 'bot' 
        ? '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="11" width="18" height="10" rx="2"/><circle cx="12" cy="5" r="2"/><path d="M12 7v4"/><line x1="8" y1="16" x2="8" y2="16"/><line x1="16" y1="16" x2="16" y2="16"/></svg>'
        : 'U';
    
    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    bubble.innerHTML = formatMessageText(text);
    
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(bubble);
    
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function formatMessageText(text) {
    // Escape HTML first to avoid injecting untrusted content.
    const escaped = text
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');

    // Preserve line breaks and light list formatting for readability.
    return escaped
        .replace(/^\s*-\s+/gm, '&#8226; ')
        .replace(/\n/g, '<br>');
}

function showTypingIndicator() {
    const chatMessages = chatMessagesGlobal || document.getElementById('chatMessages');
    if (!chatMessages) return;
    
    const indicator = document.createElement('div');
    indicator.className = 'message bot typing-indicator';
    indicator.id = 'typingIndicator';
    indicator.innerHTML = `
        <div class="message-avatar">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <rect x="3" y="11" width="18" height="10" rx="2"/>
                <circle cx="12" cy="5" r="2"/>
                <path d="M12 7v4"/>
                <line x1="8" y1="16" x2="8" y2="16"/>
                <line x1="16" y1="16" x2="16" y2="16"/>
            </svg>
        </div>
        <div class="message-bubble">Typing...</div>
    `;
    chatMessages.appendChild(indicator);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function removeTypingIndicator() {
    const indicator = document.getElementById('typingIndicator');
    if (indicator) {
        indicator.remove();
    }
}

// Quick Action Chips
function setupQuickActions() {
    const quickChips = document.querySelectorAll('.quick-chips button');
    const chatInput = document.getElementById('chatInput');
    
    quickChips.forEach(chip => {
        chip.addEventListener('click', function() {
            chatInput.value = this.textContent;
            chatInput.focus();
        });
    });
}

// Doctor Search
function setupDoctorSearch() {
    const symptomsInput = document.getElementById('doctorSymptoms');
    const specialtyInput = document.getElementById('doctorSpecialty');
    const searchInput = document.getElementById('doctorSearch');
    const searchBtn = document.getElementById('doctorSearchBtn');
    const doctorsGrid = document.getElementById('doctorsGrid');
    const meta = document.getElementById('doctorSearchMeta');
    const hospitalsWrap = document.getElementById('hospitalsFromSearchWrap');
    const hospitalsList = document.getElementById('hospitalsFromSearchList');

    if (!searchBtn || !doctorsGrid || !searchInput || !meta || !hospitalsWrap || !hospitalsList) {
        return;
    }

    function renderDoctors(doctors) {
        doctorsGrid.innerHTML = '';

        if (!Array.isArray(doctors) || doctors.length === 0) {
            doctorsGrid.innerHTML = `
                <div class="empty-state" style="grid-column: 1 / -1;">
                    <h3>No doctors found</h3>
                    <p>Try changing symptoms, specialty, or location.</p>
                </div>
            `;
            return;
        }

        doctors.forEach(doctor => {
            const card = document.createElement('div');
            card.className = 'doctor-card';

            const avatarName = encodeURIComponent(doctor.name || 'Doctor');
            const bookingUrl = doctor.booking_url || '#';

            card.innerHTML = `
                <img src="https://ui-avatars.com/api/?name=${avatarName}&background=667eea&color=fff&size=80" alt="Doctor">
                <h3>${doctor.name || 'Doctor'}</h3>
                <p class="specialty">${doctor.specialty || 'Specialist'}</p>
                <p class="experience">${doctor.experience || 'Experience details available on source page'}</p>
                <div class="rating">Rating: <span>${doctor.rating || 'N/A'}</span></div>
                <p class="doctor-summary">${doctor.summary || 'Open source listing for details.'}</p>
                <a class="btn-secondary" href="${bookingUrl}" target="_blank" rel="noopener noreferrer">Book Appointment</a>
            `;
            doctorsGrid.appendChild(card);
        });
    }

    function renderHospitals(hospitals) {
        hospitalsList.innerHTML = '';

        if (!Array.isArray(hospitals) || hospitals.length === 0) {
            hospitalsWrap.style.display = 'none';
            return;
        }

        hospitalsWrap.style.display = 'block';

        hospitals.forEach(hospital => {
            const item = document.createElement('div');
            item.className = 'hospital-search-item';
            item.innerHTML = `
                <h4>${hospital.name || 'Hospital'}</h4>
                <p>${hospital.details || 'Open source listing for full details.'}</p>
                <a href="${hospital.url || '#'}" target="_blank" rel="noopener noreferrer">View Details</a>
            `;
            hospitalsList.appendChild(item);
        });
    }

    async function runDoctorSearch() {
        const symptoms = symptomsInput ? symptomsInput.value.trim() : '';
        const specialty = specialtyInput ? specialtyInput.value.trim() : '';
        const location = searchInput.value.trim();

        if (!location && !symptoms && !specialty) {
            meta.textContent = 'Please enter at least symptoms, specialty, or location.';
            return;
        }

        meta.textContent = 'Searching live doctor listings...';
        doctorsGrid.innerHTML = `
            <div class="empty-state" style="grid-column: 1 / -1;">
                <h3>Searching...</h3>
                <p>Fetching doctors and hospitals from live browser scraping.</p>
            </div>
        `;

        try {
            const response = await fetch('/doctors/search', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    symptoms,
                    specialty,
                    location,
                    limit: 8
                })
            });

            const payload = await response.json();

            if (!response.ok || payload.status !== 'ok') {
                throw new Error(payload.message || 'Doctor search failed.');
            }

            meta.textContent = `Showing live results for ${payload.resolved_specialty} in ${location || 'your area'}.`;
            renderDoctors(payload.doctors || []);
            renderHospitals(payload.hospitals || []);
        } catch (error) {
            meta.textContent = `Search failed: ${error.message}`;
            doctorsGrid.innerHTML = `
                <div class="empty-state" style="grid-column: 1 / -1;">
                    <h3>Search Failed</h3>
                    <p>${error.message}</p>
                </div>
            `;
            hospitalsWrap.style.display = 'none';
        }
    }

    searchBtn.addEventListener('click', runDoctorSearch);

    [symptomsInput, specialtyInput, searchInput].forEach(input => {
        if (!input) return;
        input.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                runDoctorSearch();
            }
        });
    });
}

// Medicines Symptom Filter
function setupMedicinesFilter() {
    const filter = document.getElementById('medicineSymptomFilter');
    const medicineCards = document.querySelectorAll('#medicinesGrid .medicine-card');

    if (!filter || medicineCards.length === 0) return;

    filter.addEventListener('change', function() {
        const selected = this.value.toLowerCase();

        medicineCards.forEach(card => {
            const tags = (card.getAttribute('data-symptoms') || '')
                .toLowerCase()
                .split(',')
                .map(tag => tag.trim());

            const shouldShow = selected === 'all' || tags.includes(selected);
            card.style.display = shouldShow ? 'block' : 'none';
        });
    });
}

// Get user location for hospitals
function getUserLocation() {
    if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
            position => {
                const lat = position.coords.latitude;
                const lon = position.coords.longitude;
                updateLocationInfo(lat, lon);
            },
            error => {
                console.error('Location error:', error);
            }
        );
    }
}

function updateLocationInfo(lat, lon) {
    // This would call a geocoding API to get address
    // For now, just update the UI
    const locationInfo = document.querySelector('.location-info p');
    if (locationInfo) {
        locationInfo.textContent = `Lat: ${lat.toFixed(2)}, Lon: ${lon.toFixed(2)}`;
    }
}

// Initialize location on page load
getUserLocation();
