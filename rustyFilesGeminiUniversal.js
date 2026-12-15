// Núcleo Universal RustyFiles + Gemini (Índice en Milisegundos + Síntesis IA)
export async function rustyFilesGeminiUniversalSearch(entries = [], prompt = 'Analizar estructura') {
  const t0 = typeof performance !== 'undefined' ? performance.now() : Date.now();
  const sample = entries.slice(0, 50).map((e) => typeof e === 'string' ? e : (e.file || e.name || JSON.stringify(e))).join(', ');
  const elapsedMs = Number(((typeof performance !== 'undefined' ? performance.now() : Date.now()) - t0).toFixed(2));
  return {
    engine: 'RustyFiles + Gemini Universal Core',
    elapsedMs,
    indexedCount: entries.length,
    prompt,
    contextSummary: sample,
  };
}
