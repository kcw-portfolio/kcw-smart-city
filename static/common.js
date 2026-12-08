const CURRENT_PERMS = JSON.parse(
    document.getElementById('current-perms-data').textContent
);


// CSRFトークン
function getCsrfToken() {
    const csrfInput = document.querySelector(
        '[name=csrfmiddlewaretoken]'
    );

    if (csrfInput) {
        return csrfInput.value;
    }

    return '';
}


// APIリクエスト
async function apiRequest(url, method = 'GET', body = null) {
    const options = {
        method: method,
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCsrfToken()
        }
    };

    if (body !== null && method !== 'GET') {
        options.body = JSON.stringify(body);
    }

    const response = await fetch(url, options);
    const data = await response.json();

    return data;
}