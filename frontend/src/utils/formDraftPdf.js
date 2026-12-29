const PAGE_WIDTH = 1240;
const PAGE_HEIGHT = 1754;
const PDF_WIDTH = 595.28;
const PDF_HEIGHT = 841.89;

function wrapText(ctx, value, maxWidth) {
  const words = String(value ?? "").split(/\s+/).filter(Boolean);
  if (!words.length) return [""];
  const lines = [];
  let line = "";
  for (const word of words) {
    const next = line ? `${line} ${word}` : word;
    if (line && ctx.measureText(next).width > maxWidth) {
      lines.push(line);
      line = word;
    } else {
      line = next;
    }
  }
  if (line) lines.push(line);
  return lines;
}

function addText(ctx, value, x, y, lineHeight, maxWidth) {
  const lines = wrapText(ctx, value, maxWidth);
  lines.forEach((line, index) => ctx.fillText(line, x, y + index * lineHeight));
  return lines.length;
}

function makeFieldRows(draft, editedValues) {
  const mapped = (draft.mapped_fields || []).map((field) => ({
    label: field.label || field.field_key,
    value: Object.hasOwn(editedValues, field.field_key) ? editedValues[field.field_key] : field.value,
    source: field.source_document_name || "Document Vault",
    page: field.source_page || field.page_number,
    status: field.status || "Review required",
    confidence: field.confidence,
    missing: false,
  }));
  const missing = (draft.missing_fields || []).map((field) => ({
    label: field.label || field.field_key,
    value: Object.hasOwn(editedValues, field.field_key) ? editedValues[field.field_key] : "",
    source: field.supporting_document || "Manual entry",
    page: null,
    status: Object.hasOwn(editedValues, field.field_key) && editedValues[field.field_key]
      ? "Entered by applicant — verify"
      : "Not found in vault",
    confidence: null,
    missing: true,
  }));
  return { mapped, missing };
}

function drawPageHeader(ctx, formTitle, approved, firstPage) {
  ctx.fillStyle = "#10243A";
  ctx.fillRect(0, 0, PAGE_WIDTH, firstPage ? 365 : 190);
  ctx.fillStyle = "#A7C2EE";
  ctx.font = "700 30px Inter, 'Noto Sans Devanagari', 'Noto Sans Telugu', Arial, sans-serif";
  ctx.fillText("JANSAARTHI-AI", 76, 76);
  ctx.fillStyle = "#B7C9D9";
  ctx.font = "500 15px Inter, Arial, sans-serif";
  ctx.fillText("CIVIC INTELLIGENCE PLATFORM  •  APPLICATION DRAFT", 78, 104);
  if (firstPage) {
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "700 39px Inter, 'Noto Sans Devanagari', 'Noto Sans Telugu', Arial, sans-serif";
    const titleLines = wrapText(ctx, formTitle || "Government Application Form", 1060);
    titleLines.slice(0, 2).forEach((line, index) => ctx.fillText(line, 76, 190 + index * 52));
    ctx.fillStyle = "#D7E6F2";
    ctx.font = "500 18px Inter, Arial, sans-serif";
    ctx.fillText(approved ? "Status: Approved draft • Review before official submission" : "Status: Review draft • Not submitted to any government portal", 78, 300);
  } else {
    ctx.fillStyle = "#FFFFFF";
    ctx.font = "600 22px Inter, 'Noto Sans Devanagari', 'Noto Sans Telugu', Arial, sans-serif";
    ctx.fillText(formTitle || "Government Application Form", 76, 154);
  }
}

function drawFieldCard(ctx, field, y) {
  const x = 76;
  const width = PAGE_WIDTH - 152;
  const innerX = x + 30;
  const innerWidth = width - 60;
  const label = String(field.label || "Field");
  const value = String(field.value ?? "").trim() || (field.missing ? "Not found — enter manually if required" : "No value entered");
  const sourceText = field.page ? `Source: ${field.source} • page ${field.page}` : `Reference: ${field.source}`;
  const valueFont = "500 22px Inter, 'Noto Sans Devanagari', 'Noto Sans Telugu', Arial, sans-serif";
  const sourceFont = "400 16px Inter, 'Noto Sans Devanagari', 'Noto Sans Telugu', Arial, sans-serif";
  ctx.font = valueFont;
  const valueLines = wrapText(ctx, value, innerWidth - 12);
  ctx.font = sourceFont;
  const sourceLines = wrapText(ctx, sourceText, innerWidth - 12);
  const labelLines = Math.max(1, wrapText(ctx, label, innerWidth - 12).length);
  const height = 43 + labelLines * 30 + 18 + valueLines.length * 31 + 12 + sourceLines.length * 23 + 26;

  ctx.fillStyle = "#FFFFFF";
  ctx.fillRect(x, y, width, height);
  ctx.strokeStyle = field.missing ? "#E6B85C" : "#D6E4F6";
  ctx.lineWidth = 2;
  ctx.strokeRect(x + 1, y + 1, width - 2, height - 2);
  ctx.fillStyle = field.missing ? "#D18A27" : "#315995";
  ctx.fillRect(x, y, 9, height);

  ctx.fillStyle = "#10243A";
  ctx.font = "700 22px Inter, 'Noto Sans Devanagari', 'Noto Sans Telugu', Arial, sans-serif";
  addText(ctx, label, innerX, y + 37, 30, innerWidth - 12);
  ctx.fillStyle = "#245B9B";
  ctx.font = valueFont;
  addText(ctx, value, innerX, y + 43 + labelLines * 30 + 18, 31, innerWidth - 12);
  ctx.fillStyle = "#607184";
  ctx.font = sourceFont;
  const sourceY = y + 43 + labelLines * 30 + 18 + valueLines.length * 31 + 12;
  addText(ctx, sourceText, innerX, sourceY, 23, innerWidth - 12);
  const confidence = Number.isFinite(field.confidence) ? ` • ${Math.round(field.confidence * 100)}% confidence` : "";
  ctx.fillStyle = field.missing ? "#9A5B0B" : "#315995";
  ctx.font = "700 14px Inter, Arial, sans-serif";
  ctx.fillText(`${field.status.replaceAll("_", " ")}${confidence}`, innerX, y + height - 16);
  return height;
}

function canvasToJpeg(canvas) {
  const dataUrl = canvas.toDataURL("image/jpeg", 0.94);
  const base64 = dataUrl.split(",", 2)[1];
  const binary = atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let index = 0; index < binary.length; index += 1) bytes[index] = binary.charCodeAt(index);
  return bytes;
}

export function createPdfFromJpegPages(pages) {
  if (!Array.isArray(pages) || pages.length === 0) throw new Error("PDF needs at least one page.");
  const encoder = new TextEncoder();
  const chunks = [];
  const offsets = [0];
  let byteLength = 0;
  const append = (value) => {
    const chunk = typeof value === "string" ? encoder.encode(value) : value;
    chunks.push(chunk);
    byteLength += chunk.length;
  };
  const object = (id, parts) => {
    offsets[id] = byteLength;
    append(`${id} 0 obj\n`);
    for (const part of parts) append(part);
    append("\nendobj\n");
  };

  append("%PDF-1.4\n%\xE2\xE3\xCF\xD3\n");
  object(1, ["<< /Type /Catalog /Pages 2 0 R >>"]);
  const pageIds = pages.map((_, index) => 3 + index * 3);
  object(2, [`<< /Type /Pages /Kids [${pageIds.map((id) => `${id} 0 R`).join(" ")}] /Count ${pages.length} >>`]);

  pages.forEach((jpegBytes, index) => {
    const pageId = pageIds[index];
    const contentId = pageId + 1;
    const imageId = pageId + 2;
    const content = encoder.encode(`q ${PDF_WIDTH} 0 0 ${PDF_HEIGHT} 0 0 cm /Im0 Do Q`);
    object(pageId, [`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${PDF_WIDTH} ${PDF_HEIGHT}] /Resources << /XObject << /Im0 ${imageId} 0 R >> >> /Contents ${contentId} 0 R >>`]);
    object(contentId, [`<< /Length ${content.length} >>\nstream\n`, content, "\nendstream"]);
    object(imageId, [
      `<< /Type /XObject /Subtype /Image /Width ${PAGE_WIDTH} /Height ${PAGE_HEIGHT} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${jpegBytes.length} >>\nstream\n`,
      jpegBytes,
      "\nendstream",
    ]);
  });

  const xrefOffset = byteLength;
  append(`xref\n0 ${offsets.length}\n0000000000 65535 f \n`);
  for (let id = 1; id < offsets.length; id += 1) append(`${String(offsets[id]).padStart(10, "0")} 00000 n \n`);
  append(`trailer\n<< /Size ${offsets.length} /Root 1 0 R >>\nstartxref\n${xrefOffset}\n%%EOF`);
  return new Blob(chunks, { type: "application/pdf" });
}

export async function buildFormDraftPdf(draft, editedValues, approved) {
  if (document.fonts?.ready) await document.fonts.ready;
  const formTitle = draft.form_name || "Government Application Form";
  const { mapped, missing } = makeFieldRows(draft, editedValues || {});
  const sections = [
    { title: "Mapped values", fields: mapped, missing: false },
    { title: "Other requested details", fields: missing, missing: true },
  ].filter((section) => section.fields.length > 0);
  if (!sections.length) sections.push({ title: "Application details", fields: [{ label: "No fields were returned", value: "", source: "", status: "Review the uploaded form", missing: true }], missing: true });

  const pages = [];
  let pageNumber = 0;
  let canvas;
  let ctx;
  let y;
  const makePage = () => {
    canvas = document.createElement("canvas");
    canvas.width = PAGE_WIDTH;
    canvas.height = PAGE_HEIGHT;
    ctx = canvas.getContext("2d");
    if (!ctx) throw new Error("Unable to create the PDF preview.");
    pageNumber += 1;
    ctx.fillStyle = "#F5F8FC";
    ctx.fillRect(0, 0, PAGE_WIDTH, PAGE_HEIGHT);
    drawPageHeader(ctx, formTitle, approved, pageNumber === 1);
    y = pageNumber === 1 ? 405 : 240;
  };
  const finishPage = () => {
    ctx.strokeStyle = "#D8E1EA";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(76, 1664);
    ctx.lineTo(PAGE_WIDTH - 76, 1664);
    ctx.stroke();
    ctx.fillStyle = "#607184";
    ctx.font = "400 14px Inter, Arial, sans-serif";
    ctx.fillText("Draft only • Verify all information on the official application portal • Never auto-submitted", 76, 1694);
    ctx.textAlign = "right";
    ctx.fillText(`Page ${pages.length + 1}`, PAGE_WIDTH - 76, 1694);
    ctx.textAlign = "left";
    pages.push(canvasToJpeg(canvas));
  };

  makePage();
  if (draft.analysis_notice) {
    ctx.fillStyle = "#FFF7E8";
    ctx.fillRect(76, y, PAGE_WIDTH - 152, 90);
    ctx.strokeStyle = "#E6B85C";
    ctx.strokeRect(76, y, PAGE_WIDTH - 152, 90);
    ctx.fillStyle = "#765019";
    ctx.font = "500 16px Inter, 'Noto Sans Devanagari', 'Noto Sans Telugu', Arial, sans-serif";
    addText(ctx, draft.analysis_notice, 98, y + 34, 22, PAGE_WIDTH - 196);
    y += 120;
  }

  for (const section of sections) {
    if (y + 70 > 1625) {
      finishPage();
      makePage();
    }
    ctx.fillStyle = section.missing ? "#9A5B0B" : "#245B9B";
    ctx.font = "700 19px Inter, Arial, sans-serif";
    ctx.fillText(section.title.toUpperCase(), 76, y + 25);
    y += 48;
    for (const field of section.fields) {
      ctx.font = "500 22px Inter, 'Noto Sans Devanagari', 'Noto Sans Telugu', Arial, sans-serif";
      const valueLines = wrapText(ctx, String(field.value ?? "").trim() || (field.missing ? "Not found — enter manually if required" : "No value entered"), PAGE_WIDTH - 212).length;
      ctx.font = "400 16px Inter, 'Noto Sans Devanagari', 'Noto Sans Telugu', Arial, sans-serif";
      const sourceLines = wrapText(ctx, field.page ? `Source: ${field.source} • page ${field.page}` : `Reference: ${field.source}`, PAGE_WIDTH - 212).length;
      ctx.font = "700 22px Inter, 'Noto Sans Devanagari', 'Noto Sans Telugu', Arial, sans-serif";
      const labelLines = wrapText(ctx, field.label, PAGE_WIDTH - 212).length;
      const cardHeight = 43 + labelLines * 30 + 18 + valueLines * 31 + 12 + sourceLines * 23 + 26;
      if (y + cardHeight > 1625) {
        finishPage();
        makePage();
        ctx.fillStyle = section.missing ? "#9A5B0B" : "#245B9B";
        ctx.font = "700 19px Inter, Arial, sans-serif";
        ctx.fillText(`${section.title.toUpperCase()} (CONTINUED)`, 76, y + 25);
        y += 48;
      }
      y += drawFieldCard(ctx, field, y) + 18;
    }
  }
  finishPage();
  return createPdfFromJpegPages(pages);
}
