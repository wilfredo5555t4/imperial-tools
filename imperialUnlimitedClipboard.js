// Módulo Universal de Portapapeles Ilimitado (Código, Fotos y Videos sin límite del teléfono)
export class ImperialUnlimitedClipboard {
  constructor() { this.vault = []; }
  save(label, payload, kind = 'code') {
    const item = { id: Date.now(), label, kind, bytes: String(payload).length, payload, at: new Date().toISOString() };
    this.vault.unshift(item);
    return item;
  }
  latest() { return this.vault[0] || null; }
}
