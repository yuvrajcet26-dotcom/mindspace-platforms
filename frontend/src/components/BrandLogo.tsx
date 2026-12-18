import { Link } from "react-router-dom";

interface BrandLogoProps {
  showTagline?: boolean;
  compactPill?: boolean;
  to?: string;
}

export function BrandLogo({ showTagline = false, compactPill = false, to = "/" }: BrandLogoProps) {
  return (
    <Link to={to} className="inline-flex items-center gap-2.5 group shrink-0">
      <div className="h-10 w-10 rounded-xl overflow-hidden border border-[#E7E9EF] shadow-sm bg-[#0E1D19] shrink-0 transition-transform group-hover:scale-105">
        <img
          src="/mindspace-poster-logo.png"
          alt="MINDSPACE official logo"
          className="h-full w-full object-cover"
        />
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-lg font-extrabold tracking-tight text-[#182B55] leading-none">
          MINDSPACE
        </span>
        {compactPill && (
          <span className="hidden sm:inline-block rounded-full bg-[#E8E0F5] px-2.5 py-0.5 text-[11px] font-semibold text-[#182B55]">
            Where Technology Meets Emotional Support
          </span>
        )}
        {showTagline && !compactPill && (
          <div className="w-full text-[11px] font-medium text-[#454B59] leading-tight">
            Where Technology Meets Emotional Support
          </div>
        )}
      </div>
    </Link>
  );
}
