const form = document.querySelector('#difference-form');
const originInput = document.querySelector('#origin-zone');
const destinationInput = document.querySelector('#destination-zone');
const dateTimeInput = document.querySelector('#date-time');
const relationText = document.querySelector('#relation');
const destinationText = document.querySelector('#destination-time');
const statusText = document.querySelector('#status');
const zonesElement = document.querySelector('#zones');

const popularZones = [
  'America/Chihuahua',
  'America/Ciudad_de_Mexico',
  'America/New_York',
  'America/Los_Angeles',
  'Europe/Madrid',
  'Europe/London',
  'Europe/Berlin',
  'Asia/Tokyo',
  'Australia/Sydney',
  'UTC',
];

let zones = popularZones;
if (typeof Intl.supportedValuesOf === 'function') {
  zones = Intl.supportedValuesOf('timeZone');
  for (const zone of popularZones) {
    if (!zones.includes(zone)) zones.unshift(zone);
  }
}

for (const zone of zones) {
  const option = document.createElement('option');
  option.value = zone;
  zonesElement.append(option);
}

async function loadState() {
  try {
    const response = await fetch('/api/state');
    if (!response.ok) throw new Error('No se pudo cargar el estado.');
    const state = await response.json();
    if (typeof state.originZone === 'string') originInput.value = state.originZone;
    if (typeof state.destinationZone === 'string') destinationInput.value = state.destinationZone;
    if (state.lastResult) renderResult(state.lastResult);
  } catch (error) {
    statusText.textContent = error.message;
  }
}

function renderResult(result) {
  relationText.textContent = result.relation;
  destinationText.textContent = result.destinationTime;
  statusText.textContent = '';
}

document.querySelector('#swap-zones').addEventListener('click', () => {
  const origin = originInput.value;
  originInput.value = destinationInput.value;
  destinationInput.value = origin;
});

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  statusText.textContent = '';

  const originZone = originInput.value.trim();
  const destinationZone = destinationInput.value.trim();
  if (!originZone || !destinationZone) {
    statusText.textContent = 'Indica una zona de origen y una zona de destino.';
    return;
  }

  try {
    const response = await fetch('/api/calculate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        originZone,
        destinationZone,
        dateTime: dateTimeInput.value,
      }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.message || 'No se pudo calcular la diferencia.');
    renderResult(result);
  } catch (error) {
    statusText.textContent = error.message;
  }
});

loadState();
