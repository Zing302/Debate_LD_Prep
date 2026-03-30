/**
 * streamPost — POSTs JSON to a URL and reads the SSE response stream.
 *
 * @param {string} url
 * @param {object} body
 * @param {(chunk: string) => void} onChunk   called for every text chunk
 * @param {() => void}             onDone    called when stream ends
 */
export async function streamPost(url, body, onChunk, onDone) {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });

  if (!res.ok) {
    const text = await res.text();
    onChunk(`ERROR ${res.status}: ${text}`);
    onDone();
    return;
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop(); // keep incomplete last line
    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const chunk = line.slice(6);
        if (chunk === '[DONE]') {
          onDone();
          return;
        }
        // Decode newlines that were escaped for SSE framing
        onChunk(chunk.replace(/\|\|n\|\|/g, '\n'));
      }
    }
  }
  onDone();
}
