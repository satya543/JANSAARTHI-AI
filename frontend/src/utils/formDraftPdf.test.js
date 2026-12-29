import { afterEach, describe, expect, it, vi } from 'vitest';
import { buildFormDraftPdf, createPdfFromJpegPages } from './formDraftPdf';

const readBlobText = (blob) => new Promise((resolve, reject) => {
  const reader = new FileReader();
  reader.onload = () => resolve(new TextDecoder().decode(reader.result));
  reader.onerror = reject;
  reader.readAsArrayBuffer(blob);
});

afterEach(() => vi.restoreAllMocks());

describe('Form Assistant PDF export', () => {
  it('creates a valid multi-page PDF container from rendered pages', async () => {
    const blob = createPdfFromJpegPages([
      new Uint8Array([0xff, 0xd8, 0xff, 0xd9]),
      new Uint8Array([0xff, 0xd8, 0xff, 0xd9]),
    ]);

    expect(blob.type).toBe('application/pdf');
    const pdfText = await readBlobText(blob);
    expect(pdfText.startsWith('%PDF-1.4')).toBe(true);
    expect(pdfText).toContain('/Count 2');
    expect(pdfText).toContain('/Subtype /Image');
    expect(pdfText).toContain('%%EOF');
  });

  it('rejects an empty page list', () => {
    expect(() => createPdfFromJpegPages([])).toThrow('PDF needs at least one page.');
  });

  it('renders mapped and missing values into the PDF layout', async () => {
    const context = {
      measureText: (text) => ({ width: String(text).length * 10 }),
      fillRect: vi.fn(),
      strokeRect: vi.fn(),
      fillText: vi.fn(),
      beginPath: vi.fn(),
      moveTo: vi.fn(),
      lineTo: vi.fn(),
      stroke: vi.fn(),
    };
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(context);
    vi.spyOn(HTMLCanvasElement.prototype, 'toDataURL').mockReturnValue('data:image/jpeg;base64,/9j/2Q==');

    const blob = await buildFormDraftPdf({
      id: 'synthetic-draft',
      form_name: 'Synthetic Scholarship Form',
      mapped_fields: [{ field_key: 'full_name', label: 'Applicant Name', value: 'Test Citizen', status: 'VERIFIED_FROM_DOCUMENT', source_document_name: 'Synthetic ID', confidence: 0.94 }],
      missing_fields: [{ field_key: 'district', label: 'District', supporting_document: 'Residence Certificate' }],
    }, {}, false);

    expect(blob.type).toBe('application/pdf');
    expect(context.fillText).toHaveBeenCalledWith('Applicant Name', expect.any(Number), expect.any(Number));
    expect(context.fillText).toHaveBeenCalledWith('Test Citizen', expect.any(Number), expect.any(Number));
    expect(context.fillText).toHaveBeenCalledWith('District', expect.any(Number), expect.any(Number));
    expect((await readBlobText(blob))).toContain('/Count 1');
  });
});
