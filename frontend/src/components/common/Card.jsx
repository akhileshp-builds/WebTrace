import React from 'react';

export default function Card({ children, className = '', hover = false, ...props }) {
  return (
    <div
      className={`bg-[#121215] border border-[#242429] rounded-xl ${
        hover ? 'hover:border-[#FF5500]/50 hover:bg-[#1A1A1E]/80 transition-all duration-150' : ''
      } ${className}`}
      {...props}
    >
      {children}
    </div>
  );
}
