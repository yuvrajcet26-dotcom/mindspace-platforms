import React, { useRef } from "react";
import { Upload } from "lucide-react";

interface PhotoInputProps {
  label: string;
  value: string;
  onChange: (val: string) => void;
  required?: boolean;
  placeholder?: string;
}

export function PhotoInput({
  label,
  value,
  onChange,
  required = false,
  placeholder = "Paste image URL or upload photo",
}: PhotoInputProps) {
  const fileRef = useRef<HTMLInputElement | null>(null);

  const handleFile = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const img = new Image();
      img.onload = () => {
        const canvas = document.createElement("canvas");
        const maxSide = 300;
        const scale = Math.min(1, maxSide / Math.max(img.width, img.height));
        canvas.width = Math.round(img.width * scale);
        canvas.height = Math.round(img.height * scale);
        const ctx = canvas.getContext("2d");
        if (ctx) {
          ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
          onChange(canvas.toDataURL("image/jpeg", 0.85));
        } else {
          onChange(String(reader.result || ""));
        }
      };
      img.src = String(reader.result || "");
    };
    reader.readAsDataURL(file);
  };

  return (
    <div className="space-y-1.5">
      <label className="block text-xs font-semibold text-[#182B55]">
        {label} {required && <span className="text-[#9D174D]">* (Mandatory)</span>}
      </label>
      <div className="flex items-center gap-2.5">
        {value ? (
          <img
            src={value}
            alt="Preview"
            className="h-11 w-11 rounded-xl object-cover border border-[#E7E9EF] shrink-0 bg-white"
          />
        ) : (
          <div className="h-11 w-11 rounded-xl border border-dashed border-[#B8A4D9] bg-[#E8E0F5]/30 flex items-center justify-center text-[10px] text-[#454B59] shrink-0">
            Photo
          </div>
        )}
        <input
          required={required}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
          className="flex-1 rounded-xl border border-[#E7E9EF] bg-white px-3 py-2 text-xs sm:text-sm"
        />
        <input ref={fileRef} type="file" accept="image/*" onChange={handleFile} className="hidden" />
        <button
          type="button"
          onClick={() => fileRef.current?.click()}
          className="rounded-xl border border-[#E7E9EF] bg-[#E5EFFB]/70 px-3 py-2 text-xs font-semibold text-[#182B55] hover:bg-[#E5EFFB] inline-flex items-center gap-1 shrink-0"
        >
          <Upload className="h-3.5 w-3.5" /> Upload
        </button>
      </div>
    </div>
  );
}
