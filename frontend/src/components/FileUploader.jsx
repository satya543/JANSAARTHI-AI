import { useRef, useState } from 'react';
import { UploadCloud, FileText, X } from 'lucide-react';
import toast from 'react-hot-toast';

const ACCEPTED_TYPES = ['application/pdf', 'image/jpeg', 'image/png'];
const MAX_SIZE_BYTES = 10 * 1024 * 1024;

export default function FileUploader({ selectedFile, onFileSelect }) {
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef(null);

  const validateAndSet = (file) => {
    if (!file) return;
    if (!ACCEPTED_TYPES.includes(file.type)) {
      toast.error('Only PDF, JPG, and PNG files are supported.');
      return;
    }
    if (file.size > MAX_SIZE_BYTES) {
      toast.error('File size must be under 10 MB.');
      return;
    }
    onFileSelect(file);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    validateAndSet(e.dataTransfer.files?.[0]);
  };

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      className={`rounded-2xl border-2 border-dashed p-8 text-center transition-all duration-300 ${
        dragging
          ? 'border-[#405B43] bg-[#DCE3C8]/70'
          : 'border-[#B7C5A5] bg-[#E8EDDC]/60 hover:border-[#405B43]'
      }`}
    >
      <input
        ref={inputRef}
        type="file"
        accept=".pdf,.jpg,.jpeg,.png"
        className="hidden"
        aria-label="Upload official document"
        onChange={(e) => validateAndSet(e.target.files?.[0])}
      />

      {selectedFile ? (
        <div className="mx-auto flex max-w-md items-center justify-between rounded-xl border border-[#B7C5A5] bg-[#F5F2E8] p-4">
          <div className="flex items-center gap-3 min-w-0">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-[#DCE3C8] text-[#293F30]">
              <FileText className="h-5 w-5" />
            </div>
            <div className="text-left min-w-0">
              <p className="truncate text-sm font-semibold text-[#293F30]">{selectedFile.name}</p>
              <p className="text-xs text-[#30352F]/70">{(selectedFile.size / 1024).toFixed(1)} KB</p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => onFileSelect(null)}
            className="rounded-full p-1.5 text-[#30352F]/60 hover:bg-[#D8D0BD] hover:text-[#293F30]"
            aria-label="Remove selected file"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      ) : (
        <div className="space-y-3">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-[#DCE3C8] text-[#293F30]">
            <UploadCloud className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-semibold text-[#293F30]">
              Drag &amp; drop your official document here
            </p>
            <p className="mt-1 text-xs text-[#30352F]/75">
              Supports Aadhaar, PAN, Income/Caste Certificate, Ration Card (PDF, JPG, PNG up to 10 MB)
            </p>
          </div>
          <button
            type="button"
            onClick={() => inputRef.current?.click()}
            className="inline-flex items-center gap-2 rounded-full bg-[#405B43] px-5 py-2 text-xs font-semibold text-[#F5F2E8] hover:bg-[#293F30] transition-colors"
          >
            Browse Files
          </button>
        </div>
      )}
    </div>
  );
}
