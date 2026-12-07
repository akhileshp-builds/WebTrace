import React from 'react';
import { AlertTriangle, RotateCcw } from 'lucide-react';
import Button from './Button';

export default function ErrorState({ title = 'Something went wrong', message, onRetry }) {
  return (
    <div className="flex flex-col items-center justify-center text-center py-10 px-6 bg-[#121215] border border-[rgba(255,85,0,0.3)] rounded-xl">
      <AlertTriangle className="w-8 h-8 text-[#FF5500] mb-3" />
      <h3 className="text-base font-semibold text-white mb-1">{title}</h3>
      {message && <p className="text-sm text-[#A1A1AA] max-w-md mb-4">{message}</p>}
      {onRetry && (
        <Button variant="secondary" size="sm" onClick={onRetry}>
          <RotateCcw className="w-3.5 h-3.5" />
          Try Again
        </Button>
      )}
    </div>
  );
}
