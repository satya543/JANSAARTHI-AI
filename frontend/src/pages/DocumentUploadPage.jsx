import { useState } from 'react';
import toast from 'react-hot-toast';
import { Sparkles, Upload } from 'lucide-react';
import AppLayout from '../components/AppLayout';
import FileUploader from '../components/FileUploader';
import PdfPreview from '../components/PdfPreview';
import FormField from '../components/FormField';
import { documentService } from '../services/domainServices';

const DOC_TYPES = [
  'Aadhaar Card',
  'PAN Card',
  'Income Certificate',
  'Caste Certificate',
  'Ration Card',
  'Landholding Record',
  'Bank Passbook',
];

export default function DocumentUploadPage() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [documentType, setDocumentType] = useState('Aadhaar Card');
  const [notes, setNotes] = useState('');
  const [uploading, setUploading] = useState(false);
  const [uploadedDoc, setUploadedDoc] = useState(null);

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      toast.error('Please select a document file first.');
      return;
    }
    setUploading(true);
    try {
      const res = await documentService.uploadDocument({
        file: selectedFile,
        documentType,
        notes,
      });
      setUploadedDoc(res.document);
      toast.success('Document uploaded & AI fields extracted!');
      setSelectedFile(null);
      setNotes('');
    } catch (err) {
      toast.error(err.message || 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-extrabold text-navy-800">Government Document Upload</h1>
          <p className="text-sm text-slate-600">
            Upload official certificates for AI OCR extraction and instant scheme matching.
          </p>
        </div>

        <div className="grid gap-6 lg:grid-cols-12">
          <form
            onSubmit={handleUpload}
            className="lg:col-span-6 space-y-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-2xs"
          >
            <FormField label="Document Category" required>
              <select
                value={documentType}
                onChange={(e) => setDocumentType(e.target.value)}
                className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none"
              >
                {DOC_TYPES.map((dt) => (
                  <option key={dt} value={dt}>
                    {dt}
                  </option>
                ))}
              </select>
            </FormField>

            <FileUploader selectedFile={selectedFile} onFileSelect={setSelectedFile} />

            <FormField label="Notes (Optional)" hint="e.g. Issued by Mandal Tahsildar, 2026">
              <input
                type="text"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Any reference details..."
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none"
              />
            </FormField>

            <button
              type="submit"
              disabled={uploading || !selectedFile}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-navy-800 py-3 text-sm font-bold text-white hover:bg-navy-700 disabled:opacity-50 transition-colors"
            >
              <Upload className="h-4 w-4" />
              {uploading ? 'Uploading & Running OCR...' : 'Upload & Extract Fields'}
            </button>
          </form>

          <div className="lg:col-span-6 space-y-3">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-teal-700">
              <Sparkles className="h-4 w-4" />
              <span>AI Document Preview &amp; Extracted Data</span>
            </div>
            <PdfPreview document={uploadedDoc} />
          </div>
        </div>
      </div>
    </AppLayout>
  );
}
