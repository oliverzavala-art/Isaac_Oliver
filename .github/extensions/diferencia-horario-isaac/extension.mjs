import http from 'node:http';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  CanvasError,
  createCanvas,
  joinSession,
} from '@github/copilot-sdk/extension';
import declaration from './extension.json' with { type: 'json' };

const directory = path.dirname(fileURLToPath(import.meta.url));
const instances = new Map();

function zoneOffsetMinutes(date, zone) {
  const parts = new Intl.DateTimeFormat('en-US', {
    timeZone: zone,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hourCycle: 'h23',
  }).formatToParts(date);

  const values = Object.fromEntries(
    parts.filter((part) => part.type !== 'literal').map((part) => [part.type, part.value]),
  );
  const asUtc = Date.UTC(
    Number(values.year),
    Number(values.month) - 1,
    Number(values.day),
    Number(values.hour),
    Number(values.minute),
    Number(values.second),
  );
  return Math.round((asUtc - date.getTime()) / 60000);
}

function toInstant(dateValue, originZone) {
  if (!dateValue) return new Date();

  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(dateValue) || /(?:Z|[+-]\d{2}:?\d{2})$/.test(dateValue)) {
    const date = new Date(dateValue);
    if (Number.isNaN(date.getTime())) {
      throw new CanvasError('INVALID_DATETIME', 'La fecha y hora no son validas.');
    }
    return date;
  }

  const match = dateValue.match(/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?/);
  if (!match) {
    throw new CanvasError('INVALID_DATETIME', 'La fecha y hora no son validas.');
  }
  const [, year, month, day, hour, minute, second = '0'] = match;
  const wallTimeUtc = Date.UTC(
    Number(year),
    Number(month) - 1,
    Number(day),
    Number(hour),
    Number(minute),
    Number(second),
  );

  let guess = wallTimeUtc;
  for (let index = 0; index < 3; index += 1) {
    const offset = zoneOffsetMinutes(new Date(guess), originZone);
    const nextGuess = wallTimeUtc - offset * 60000;
    if (nextGuess === guess) break;
    guess = nextGuess;
  }
  return new Date(guess);
}

function calculateDifference(originZone, destinationZone, dateTime) {
  try {
    const date = toInstant(dateTime, originZone);
    const destinationOffset = zoneOffsetMinutes(date, destinationZone);
    const originOffset = zoneOffsetMinutes(date, originZone);
    const differenceMinutes = destinationOffset - originOffset;
    const absoluteMinutes = Math.abs(differenceMinutes);
    const hours = Math.floor(absoluteMinutes / 60);
    const minutes = absoluteMinutes % 60;
    const relation = differenceMinutes === 0
      ? 'Misma hora'
      : `${hours ? `${hours} h` : ''}${hours && minutes ? ' ' : ''}${minutes ? `${minutes} min` : ''} ${differenceMinutes > 0 ? 'adelantado' : 'atrasado'}`;

    const destinationTime = new Intl.DateTimeFormat('es-MX', {
      timeZone: destinationZone,
      dateStyle: 'full',
      timeStyle: 'medium',
    }).format(date);

    return {
      originZone,
      destinationZone,
      differenceMinutes,
      relation,
      destinationTime,
    };
  } catch (error) {
    if (error instanceof CanvasError) {
      throw error;
    }
    throw new CanvasError(
      'INVALID_TIME_ZONE',
      `Una zona horaria no es valida: ${originZone} / ${destinationZone}`,
    );
  }
}

function jsonResponse(response, statusCode, value) {
  response.writeHead(statusCode, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
  });
  response.end(JSON.stringify(value));
}

async function readJson(request) {
  let body = '';
  for await (const chunk of request) {
    body += chunk;
    if (body.length > 16384) {
      throw new CanvasError('INVALID_REQUEST', 'La solicitud es demasiado grande.');
    }
  }
  if (!body) return {};
  try {
    return JSON.parse(body);
  } catch {
    throw new CanvasError('INVALID_REQUEST', 'El JSON de la solicitud no es valido.');
  }
}

async function startServer(instanceId) {
  const server = http.createServer(async (request, response) => {
    try {
      const url = new URL(request.url, 'http://127.0.0.1');
      if (request.method === 'GET' && url.pathname === '/') {
        const html = await readFile(path.join(directory, 'page.html'));
        response.writeHead(200, {
          'Content-Type': 'text/html; charset=utf-8',
          'Cache-Control': 'no-store',
        });
        response.end(html);
        return;
      }
      if (request.method === 'GET' && url.pathname === '/app.js') {
        const script = await readFile(path.join(directory, 'app.js'));
        response.writeHead(200, {
          'Content-Type': 'application/javascript; charset=utf-8',
          'Cache-Control': 'no-store',
        });
        response.end(script);
        return;
      }
      if (request.method === 'GET' && url.pathname === '/styles.css') {
        const styles = await readFile(path.join(directory, 'styles.css'));
        response.writeHead(200, {
          'Content-Type': 'text/css; charset=utf-8',
          'Cache-Control': 'no-store',
        });
        response.end(styles);
        return;
      }
      if (request.method === 'GET' && url.pathname === '/api/state') {
        jsonResponse(response, 200, instances.get(instanceId)?.state ?? {});
        return;
      }
      if (request.method === 'POST' && url.pathname === '/api/calculate') {
        const input = await readJson(request);
        const result = calculateDifference(
          typeof input.originZone === 'string' ? input.originZone : '',
          typeof input.destinationZone === 'string' ? input.destinationZone : '',
          typeof input.dateTime === 'string' ? input.dateTime : '',
        );
        const state = instances.get(instanceId)?.state ?? {};
        state.originZone = result.originZone;
        state.destinationZone = result.destinationZone;
        state.lastResult = result;
        instances.get(instanceId).state = state;
        jsonResponse(response, 200, result);
        return;
      }
      jsonResponse(response, 404, { error: 'Not found' });
    } catch (error) {
      const statusCode = error instanceof CanvasError ? 400 : 500;
      jsonResponse(response, statusCode, {
        code: error instanceof CanvasError ? error.code : 'INTERNAL_ERROR',
        message: error instanceof Error ? error.message : 'Error interno.',
      });
    }
  });

  await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', resolve);
  });

  const address = server.address();
  if (!address || typeof address === 'string') {
    server.close();
    throw new CanvasError('SERVER_START_FAILED', 'No se pudo iniciar el servidor del lienzo.');
  }

  return {
    server,
    url: `http://127.0.0.1:${address.port}`,
    state: {},
  };
}

const actionHandlers = {
  calculate_difference: async ({ instanceId, input }) => {
    const state = instances.get(instanceId) ?? await startServer(instanceId);
    if (!instances.has(instanceId)) instances.set(instanceId, state);
    const result = calculateDifference(
      input.originZone,
      input.destinationZone,
      input.dateTime,
    );
    state.state = {
      originZone: input.originZone,
      destinationZone: input.destinationZone,
      lastResult: result,
    };
    return result;
  },
  set_zones: async ({ instanceId, input }) => {
    const state = instances.get(instanceId) ?? await startServer(instanceId);
    if (!instances.has(instanceId)) instances.set(instanceId, state);
    state.state = {
      originZone: input.originZone,
      destinationZone: input.destinationZone,
    };
    return state.state;
  },
};

await joinSession({
  canvases: declaration.canvases.map((canvas) =>
    createCanvas({
      ...canvas,
      actions: canvas.actions?.map((action) => ({
        ...action,
        handler: actionHandlers[action.name],
      })),
      open: async ({ instanceId }) => {
        let instance = instances.get(instanceId);
        if (!instance) {
          instance = await startServer(instanceId);
          instances.set(instanceId, instance);
        }
        return instance.url;
      },
      onClose: async ({ instanceId }) => {
        const instance = instances.get(instanceId);
        if (instance) {
          await new Promise((resolve) => instance.server.close(resolve));
          instances.delete(instanceId);
        }
      },
    }),
  ),
});
