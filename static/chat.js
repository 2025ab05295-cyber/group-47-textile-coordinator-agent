const form = document.querySelector('#chat-form');
const input = document.querySelector('#message');
const send = document.querySelector('#send');
const messages = document.querySelector('#messages');
const progress = document.querySelector('#progress');
const mode = document.querySelector('#mode');
const batches = document.querySelector('#batches');
const batchSummary = document.querySelector('#batch-summary');
const lots = document.querySelector('#output-lots');

const statusLabels = {
  failed: 'Blocked or failed',
  clarification: 'Clarification',
  pending_approval: 'Confirmation needed',
  simulated: 'Simulation recorded',
};

function appendMessage(text, role, status) {
  const article = document.createElement('article');
  article.className = `message ${role}`;
  if (statusLabels[status]) {
    const label = document.createElement('span');
    label.className = `message-status ${status}`;
    label.textContent = statusLabels[status];
    article.append(label);
  }
  article.append(document.createTextNode(text));
  messages.append(article);
  messages.scrollTop = messages.scrollHeight;
}

function formatWeight(value) {
  return `${value.toLocaleString(undefined, { maximumFractionDigits: 3 })} kg`;
}

async function refreshRecords() {
  try {
    const response = await fetch('/records');
    if (!response.ok) throw new Error('Records unavailable');
    const records = await response.json();
    batchSummary.textContent = `${records.batches.length} registered · ${records.batches.filter(batch => batch.status === 'AVAILABLE').length} ready to mix`;
    batches.replaceChildren(...records.batches.map(batch => {
      const row = document.createElement('tr');
      const batchName = document.createElement('th');
      batchName.scope = 'row';
      batchName.textContent = batch.id;
      const fibre = document.createElement('small');
      fibre.textContent = batch.classification.toLowerCase();
      batchName.append(fibre);
      row.append(batchName);
      for (const value of [
        batch.status.toLowerCase().replaceAll('_', ' '),
        formatWeight(batch.weight_kg),
        formatWeight(batch.status === 'AVAILABLE' ? batch.weight_kg : 0),
      ]) {
        const cell = document.createElement('td');
        cell.textContent = value;
        row.append(cell);
      }
      return row;
    }));
    if (!records.output_lots.length) {
      const empty = document.createElement('p');
      empty.className = 'empty';
      empty.textContent = 'No output lots recorded.';
      lots.replaceChildren(empty);
      return;
    }
    lots.replaceChildren(...records.output_lots.map(lot => {
      const item = document.createElement('article');
      const title = document.createElement('strong');
      title.textContent = lot.id;
      const sources = document.createElement('p');
      sources.textContent = `${lot.source_batch_ids.join(' + ')} · ${formatWeight(lot.total_input_weight_kg)} total intake`;
      item.append(title, sources);
      return item;
    }));
  } catch {
    batchSummary.textContent = 'Records temporarily unavailable.';
  }
}

document.querySelectorAll('[data-example]').forEach(button => {
  button.addEventListener('click', () => {
    input.value = button.dataset.example;
    input.focus();
  });
});

form.addEventListener('submit', async event => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message || send.disabled) return;
  appendMessage(message, 'operator');
  send.disabled = true;
  input.value = '';
  progress.textContent = 'Processing…';
  try {
    const response = await fetch('/chat', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({message}),
    });
    const result = await response.json();
    if (result.interpreter === 'fallback') mode.textContent = 'Demo fallback';
    if (result.interpreter === 'ollama') mode.textContent = 'Qwen3 active';
    appendMessage(result.message, 'assistant', result.status);
    await refreshRecords();
  } catch {
    appendMessage('The chat connection was interrupted. Check the records before retrying.', 'assistant', 'failed');
  } finally {
    progress.textContent = '';
    send.disabled = false;
    input.focus();
  }
});

refreshRecords();
