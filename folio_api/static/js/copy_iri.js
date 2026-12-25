/**
 * Copies the address shown in #iri-value and tells the reader whether it worked.
 * Every copy button uses this: the entity pages and the explorer's details.
 */
const COPY_FEEDBACK_MS = 2000;

// Screen readers announce text put into a region that is already on the page.
const copyStatus = document.createElement('div');
copyStatus.className = 'sr-only';
copyStatus.setAttribute('role', 'status');
document.body.appendChild(copyStatus);

async function copyIRI(button) {
    const iriElement = document.getElementById('iri-value');
    const iri = iriElement.getAttribute('title') || iriElement.textContent.trim();
    try {
        // Browsers offer no clipboard to a page served without HTTPS.
        await navigator.clipboard.writeText(iri);
    } catch (_) {
        showCopyError();
        return;
    }
    copyStatus.textContent = 'IRI copied to clipboard';
    if (button.dataset.copied) return;
    button.dataset.copied = 'true';
    const icon = [...button.childNodes];
    button.replaceChildren('✓');
    setTimeout(() => {
        button.replaceChildren(...icon);
        delete button.dataset.copied;
        copyStatus.textContent = '';
    }, COPY_FEEDBACK_MS);
}

function showCopyError() {
    const notification = document.createElement('div');
    notification.className = 'fixed bottom-4 right-4 z-50 px-4 py-2 rounded shadow-lg bg-red-700 text-white text-sm';
    notification.setAttribute('role', 'alert');
    notification.textContent = 'Failed to copy to clipboard';
    document.body.appendChild(notification);
    setTimeout(() => notification.remove(), COPY_FEEDBACK_MS + 1000);
}
