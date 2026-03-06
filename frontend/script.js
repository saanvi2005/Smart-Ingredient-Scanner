
// API Configuration
const API_BASE_URL = 'http://localhost:8000';

// DOM Elements
const imageInput = document.getElementById('imageInput');
const imagePreview = document.getElementById('imagePreview');
const previewImage = document.getElementById('previewImage');
const scanBtn = document.getElementById('scanBtn');
const uploadCard = document.getElementById('uploadCard');
const resultsSection = document.getElementById('resultsSection');
const loadingOverlay = document.getElementById('loadingOverlay');
const rawText = document.getElementById('rawText');
const ingredientsList = document.getElementById('ingredientsList');
const summary = document.getElementById('summary');

// Event Listeners
imageInput.addEventListener('change', handleImageUpload);

function handleImageUpload(event) {
    const file = event.target.files[0];
    if (file) {
        const reader = new FileReader();
        
        reader.onload = function(e) {
            previewImage.src = e.target.result;
            imagePreview.style.display = 'block';
            scanBtn.disabled = false;
        }
        
        reader.readAsDataURL(file);
    }
}

function removeImage() {
    imageInput.value = '';
    imagePreview.style.display = 'none';
    previewImage.src = '';
    scanBtn.disabled = true;
}

async function scanIngredients() {
    const file = imageInput.files[0];
    if (!file) return;

    // Show loading
    loadingOverlay.style.display = 'flex';

    const formData = new FormData();
    formData.append('image', file);

    try {
        const response = await fetch(`${API_BASE_URL}/scan`, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        // Hide loading
        loadingOverlay.style.display = 'none';

        if (data.error) {
            showError(data.error);
            return;
        }

        displayResults(data);
        
    } catch (error) {
        loadingOverlay.style.display = 'none';
        showError('Failed to connect to the server. Make sure the backend is running.');
        console.error('Error:', error);
    }
}

function displayResults(data) {
    // Hide upload card and show results
    uploadCard.style.display = 'none';
    resultsSection.style.display = 'block';

    // Display raw text
    rawText.textContent = data.raw_text || 'No text detected';

    // Display summary with disease risks (ML output)
    if (data.ingredients && data.ingredients.aggregate_risks) {
        displayDiseaseSummary(data.ingredients);
    } else {
        // Fallback for old format
        displayIngredients(data.ingredients);
        displaySummary(data.ingredients);
    }
}

function displayDiseaseSummary(mlResult) {
    // ML result has: ingredients[], aggregate_risks{}, overall_status, total_ingredients
    
    const risks = mlResult.aggregate_risks;
    const overall = mlResult.overall_status;
    const total = mlResult.total_ingredients;
    
    // Display overall status
    let statusClass = 'summary-safe';
    if (overall === 'Moderate Risk') statusClass = 'summary-caution';
    if (overall === 'High Risk') statusClass = 'summary-harmful';
    
    summary.innerHTML = `
        <div class="overall-status ${statusClass}">
            <strong>${overall}</strong> - ${total} ingredients analyzed
        </div>
    `;
    
    // Display disease-specific risks
    const diseaseNames = {
        'diabetes': 'Diabetes',
        'hypertension': 'Hypertension', 
        'heart': 'Heart Disease',
        'obesity': 'Obesity',
        'kidney': 'Kidney Disease'
    };
    
    let diseaseHtml = '<div class="disease-risks">';
    for (const [disease, risk] of Object.entries(risks)) {
        const name = diseaseNames[disease] || disease;
        const percentage = Math.round(risk);
        
        let riskLevel = 'safe';
        let color = '#28a745';
        if (percentage >= 60) {
            riskLevel = 'high';
            color = '#dc3545';
        } else if (percentage >= 30) {
            riskLevel = 'moderate';
            color = '#ffc107';
        }
        
        diseaseHtml += `
            <div class="disease-item">
                <span class="disease-name">${name}</span>
                <div class="disease-bar-container">
                    <div class="disease-bar" style="width: ${percentage}%; background: ${color};"></div>
                </div>
                <span class="disease-percentage" style="color: ${color};">${percentage}%</span>
            </div>
        `;
    }
    diseaseHtml += '</div>';
    
    // Display individual ingredients
    displayIngredients(mlResult.ingredients);
    
    // Append disease risks after ingredients
    const diseaseSection = document.createElement('div');
    diseaseSection.className = 'disease-section';
    diseaseSection.innerHTML = `<h3>Disease Risk Analysis</h3>${diseaseHtml}`;
    resultsSection.appendChild(diseaseSection);
}

function displayIngredients(ingredients) {
    ingredientsList.innerHTML = '';

    if (!ingredients || ingredients.length === 0) {
        ingredientsList.innerHTML = '<div class="ingredient-item">No ingredients detected</div>';
        return;
    }

    // Handle both old format (array) and new format (object with ingredients array)
    const ingList = Array.isArray(ingredients) ? ingredients : ingredients.ingredients || [];

    ingList.forEach(ingredient => {
        const ingredientElement = document.createElement('div');
        ingredientElement.className = 'ingredient-item';
        
        // New ML format has risk_level, old has score
        const riskLevel = ingredient.risk_level || ingredient.score || 'unknown';
        const riskClass = getRiskClass(riskLevel);
        const riskText = getRiskText(riskLevel);
        
        // Get category if available
        const category = ingredient.category || '';
        
        const riskDescription = ingredient.risk || 
            (ingredient.risks ? `Diabetes: ${Math.round(ingredient.risks.diabetes || 0)}%, Heart: ${Math.round(ingredient.risks.heart || 0)}%` : 'Unknown risk');

        ingredientElement.innerHTML = `
            <div class="ingredient-info">
                <div class="ingredient-name">${ingredient.ingredient}</div>
                ${category ? `<div class="ingredient-category">${category}</div>` : ''}
            </div>
            <div class="ingredient-risk ${riskClass}" title="${riskDescription}">
                ${riskText}
            </div>
        `;

        ingredientsList.appendChild(ingredientElement);
    });
}

function displaySummary(ingredients) {
    if (!ingredients) return;

    const counts = {
        safe: 0,
        caution: 0,
        harmful: 0,
        unknown: 0
    };

    // Handle both formats
    const ingList = Array.isArray(ingredients) ? ingredients : ingredients.ingredients || [];

    ingList.forEach(ing => {
        const score = (ing.risk_level || ing.score || '').toLowerCase();
        if (score === 'safe') counts.safe++;
        else if (score === 'caution') counts.caution++;
        else if (score === 'harmful') counts.harmful++;
        else counts.unknown++;
    });

    summary.innerHTML = `
        ${counts.safe > 0 ? `<span class="summary-item summary-safe">${counts.safe} Safe</span>` : ''}
        ${counts.caution > 0 ? `<span class="summary-item summary-caution">${counts.caution} Caution</span>` : ''}
        ${counts.harmful > 0 ? `<span class="summary-item summary-harmful">${counts.harmful} Harmful</span>` : ''}
        ${counts.unknown > 0 ? `<span class="summary-item summary-unknown">${counts.unknown} Unknown</span>` : ''}
    `;
}

function getRiskClass(score) {
    switch (score?.toLowerCase()) {
        case 'safe': return 'risk-safe';
        case 'caution': return 'risk-caution';
        case 'harmful': return 'risk-harmful';
        default: return 'risk-unknown';
    }
}

function getRiskText(score) {
    switch (score?.toLowerCase()) {
        case 'safe': return 'Safe';
        case 'caution': return 'Caution';
        case 'harmful': return 'Harmful';
        default: return 'Unknown';
    }
}

function resetScanner() {
    // Remove disease section if exists
    const diseaseSection = document.querySelector('.disease-section');
    if (diseaseSection) {
        diseaseSection.remove();
    }
    
    // Reset everything
    removeImage();
    uploadCard.style.display = 'block';
    resultsSection.style.display = 'none';
    rawText.textContent = '';
    ingredientsList.innerHTML = '';
    summary.innerHTML = '';
}

function showError(message) {
    alert('Error: ' + message);
}

// Drag and drop functionality
document.addEventListener('DOMContentLoaded', function() {
    const uploadCard = document.getElementById('uploadCard');
    
    uploadCard.addEventListener('dragover', function(e) {
        e.preventDefault();
        uploadCard.style.background = '#f0f0f0';
    });
    
    uploadCard.addEventListener('dragleave', function(e) {
        e.preventDefault();
        uploadCard.style.background = 'white';
    });
    
    uploadCard.addEventListener('drop', function(e) {
        e.preventDefault();
        uploadCard.style.background = 'white';
        
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            imageInput.files = files;
            handleImageUpload({ target: { files: files } });
        }
    });
});

