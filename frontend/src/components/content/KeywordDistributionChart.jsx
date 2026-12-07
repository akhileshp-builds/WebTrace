import React, { useMemo } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import Card from '../common/Card';

export default function KeywordDistributionChart({ keywords = [] }) {
  const chartData = useMemo(() => {
    const map = {};
    keywords.forEach((k) => {
      map[k.keyword] = (map[k.keyword] || 0) + k.frequency;
    });
    return Object.entries(map)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 10)
      .map(([keyword, frequency]) => ({ keyword, frequency }));
  }, [keywords]);

  if (chartData.length === 0) return null;

  return (
    <Card className="p-5">
      <h4 className="text-sm font-semibold text-white mb-4">Top Keyword Frequency Distribution</h4>
      <div className="h-60">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#242429" />
            <XAxis dataKey="keyword" stroke="#A1A1AA" fontSize={11} />
            <YAxis stroke="#A1A1AA" fontSize={11} />
            <Tooltip
              contentStyle={{
                backgroundColor: '#121215',
                borderColor: '#242429',
                borderRadius: '10px',
                fontSize: '12px',
                color: '#FFFFFF',
              }}
            />
            <Bar dataKey="frequency" fill="#FF5500" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}
