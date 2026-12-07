import React from 'react';
import { Loader2 } from 'lucide-react';

const VARIANTS = {
  primary:
    'bg-[#FF5500] hover:bg-[#FF6A1A] active:bg-[#E04800] text-white font-semibold border border-[#FF5500] hover:shadow-[0_4px_20px_rgba(255,85,0,0.25)]',
  secondary:
    'bg-[#121215] hover:bg-[#1A1A1E] text-[#E4E4E7] hover:text-white border border-[#242429] hover:border-[#FF5500] hover:shadow-[0_4px_16px_rgba(0,0,0,0.4)]',
  ghost:
    'bg-transparent hover:bg-[#1A1A1E] text-[#A1A1AA] hover:text-white border border-transparent',
  danger:
    'bg-[#121215] hover:bg-[rgba(255,85,0,0.12)] text-[#FF5500] border border-[rgba(255,85,0,0.3)] hover:border-[#FF5500]',
  outline:
    'bg-transparent hover:bg-[#1A1A1E] text-[#E4E4E7] hover:text-white border border-[#242429] hover:border-[#FF5500]',
};

const SIZES = {
  sm: 'px-3 py-1.5 text-xs rounded-[8px] gap-1.5',
  md: 'px-4 py-2 text-sm rounded-[9px] gap-2',
  lg: 'px-5 py-2.5 text-sm rounded-[10px] gap-2',
};

export default function Button({
  children,
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled = false,
  className = '',
  type = 'button',
  ...props
}) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      className={`inline-flex items-center justify-center font-medium transition-all duration-150 focus:outline-none focus:ring-2 focus:ring-[#FF5500]/40 disabled:opacity-40 disabled:cursor-not-allowed ${
        VARIANTS[variant] || VARIANTS.primary
      } ${SIZES[size] || SIZES.md} ${className}`}
      {...props}
    >
      {loading && <Loader2 className="w-4 h-4 animate-spin shrink-0" />}
      {children}
    </button>
  );
}
