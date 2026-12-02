type Transcribe = (audio: Blob, signal: AbortSignal) => Promise<string>;

/** Cumulative audio keeps the WebM/Ogg initialization header in every preview. */
export function createVoiceSession(
  mime: string,
  transcribe: Transcribe,
  onPreview: (text: string) => void,
  onPreviewError: () => void,
) {
  const chunks: Blob[] = [];
  let stage: 'recording' | 'finishing' | 'done' | 'cancelled' = 'recording';
  let previewRequest: AbortController | null = null;
  let finalRequest: AbortController | null = null;
  let lastSize = 0;
  let pausePreview = false;
  const audio = () => new Blob(chunks, { type: mime });
  return {
    append(chunk: Blob) { if (stage === 'recording' && chunk.size) chunks.push(chunk); },
    async preview() {
      if (stage !== 'recording' || previewRequest || pausePreview || !chunks.length) return;
      const snapshot = audio(); if (snapshot.size === lastSize) return;
      lastSize = snapshot.size;
      const controller = new AbortController(); previewRequest = controller;
      try {
        const text = await transcribe(snapshot, controller.signal);
        if (stage === 'recording' && !controller.signal.aborted && text.trim()) onPreview(text.trim());
      } catch (e) {
        if (stage === 'recording' && !controller.signal.aborted) {
          if ((e as { status?: number }).status === 429) pausePreview = true;
          onPreviewError();
        }
      } finally { if (previewRequest === controller) previewRequest = null; }
    },
    async finish() {
      if (stage !== 'recording') throw new DOMException('Recording is no longer active', 'AbortError');
      stage = 'finishing'; previewRequest?.abort(); previewRequest = null;
      const snapshot = audio(); chunks.length = 0;
      if (!snapshot.size) { stage = 'done'; throw new Error('Empty audio'); }
      const controller = new AbortController(); finalRequest = controller;
      try {
        const text = await transcribe(snapshot, controller.signal);
        if (controller.signal.aborted) throw new DOMException('Recording cancelled', 'AbortError');
        return text;
      } finally { if (!controller.signal.aborted) stage = 'done'; finalRequest = null; }
    },
    cancel() { stage = 'cancelled'; previewRequest?.abort(); finalRequest?.abort(); chunks.length = 0; },
  };
}

export type VoiceSession = ReturnType<typeof createVoiceSession>;
