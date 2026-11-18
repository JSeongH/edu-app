import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';

const routes = new Map([
  ['/', ['ch13_08.html', 'text/html; charset=utf-8']],
  ['/starter.json', ['starter.json', 'application/json; charset=utf-8']],
]);

const server = createServer(async (request, response) => {
  const file = routes.get(request.url);
  if (!file) {
    response.writeHead(404).end('파일이 없습니다.');
    return;
  }
  const [name, type] = file;
  try {
    const body = await readFile(new URL(name, import.meta.url));
    response.writeHead(200, { 'Content-Type': type }).end(body);
  } catch {
    response.writeHead(404).end('파일이 없습니다.');
  }
});
server.listen(8000, '127.0.0.1', () => console.log('http://127.0.0.1:8000/'));
