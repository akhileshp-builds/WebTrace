import React from 'react';
import { Link } from 'react-router-dom';
import Button from '../components/common/Button';

export default function NotFoundPage() {
  return (
    <div className="min-h-[70vh] flex flex-col items-center justify-center text-center px-4">
      <div className="text-6xl font-bold text-[#FF5500] bg-clip-text text-transparent">
        404
      </div>
      <h1 className="text-xl font-semibold text-white mt-3">Page Not Found</h1>
      <p className="text-sm text-[#A1A1AA] mt-1 max-w-md">
        The WebTrace route you requested does not exist or has moved.
      </p>
      <Link to="/" className="mt-6">
        <Button>Return Home</Button>
      </Link>
    </div>
  );
}
