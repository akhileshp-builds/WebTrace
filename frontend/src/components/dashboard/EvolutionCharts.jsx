import React from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  Area,
  AreaChart,
} from 'recharts';
import { Link } from 'react-router-dom';
import Card from '../common/Card';
import { formatDateTime } from '../../utils/dateUtils';

const PROVIDER_COLORS = {
  wayback: '#FFFFFF',
  arquivo: '#A1A1AA',
  commoncrawl: '#63636E',
  webtrace: '#FF5500',
};

export default function EvolutionCharts({ analytics }) {
  if (!analytics) return null;

  const {
    snapshots_per_year = [],
    snapshots_per_month = [],
    provider_distribution = [],
    changes_over_time = [],
    screenshot_gallery = [],
  } = analytics;

  return (
    <div className="space-y-6">
      <div className="grid lg:grid-cols-2 gap-6">
        <Card className="p-5">
          <h4 className="text-sm font-semibold text-white mb-4">Snapshots by Year</h4>
          {snapshots_per_year.length === 0 ? (
            <p className="text-xs text-[#63636E] py-12 text-center">No yearly snapshot data yet.</p>
          ) : (
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={snapshots_per_year}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#242429" />
                  <XAxis dataKey="year" stroke="#A1A1AA" fontSize={11} />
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
                  <Bar dataKey="count" fill="#FF5500" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card className="p-5">
          <h4 className="text-sm font-semibold text-white mb-4">Archive Source Distribution</h4>
          {provider_distribution.length === 0 ? (
            <p className="text-xs text-[#63636E] py-12 text-center">No provider data yet.</p>
          ) : (
            <div className="h-60 flex items-center justify-center">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={provider_distribution}
                    dataKey="count"
                    nameKey="provider"
                    cx="50%"
                    cy="50%"
                    innerRadius={50}
                    outerRadius={80}
                    paddingAngle={4}
                  >
                    {provider_distribution.map((entry) => (
                      <Cell
                        key={entry.provider}
                        fill={PROVIDER_COLORS[entry.provider] || '#63636E'}
                      />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#121215',
                      borderColor: '#242429',
                      borderRadius: '10px',
                      fontSize: '12px',
                      color: '#FFFFFF',
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card className="p-5">
          <h4 className="text-sm font-semibold text-white mb-4">Recent Monthly Snapshot Volume</h4>
          {snapshots_per_month.length === 0 ? (
            <p className="text-xs text-[#63636E] py-12 text-center">No monthly breakdown available.</p>
          ) : (
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={snapshots_per_month}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#242429" />
                  <XAxis dataKey="month" stroke="#A1A1AA" fontSize={11} />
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
                  <Area
                    type="monotone"
                    dataKey="count"
                    stroke="#FF5500"
                    fill="#FF5500"
                    fillOpacity={0.14}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>

        <Card className="p-5">
          <h4 className="text-sm font-semibold text-white mb-4">Detected Changes Over Time</h4>
          {changes_over_time.length === 0 ? (
            <p className="text-xs text-[#63636E] py-12 text-center">
              No changes logged yet. Capture snapshots or enable monitoring to track changes.
            </p>
          ) : (
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={changes_over_time}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#242429" />
                  <XAxis dataKey="month" stroke="#A1A1AA" fontSize={11} />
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
                  <Bar dataKey="count" fill="#FFFFFF" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>
      </div>

      {screenshot_gallery.length > 0 && (
        <Card className="p-5">
          <h4 className="text-sm font-semibold text-white mb-4">
            WebTrace Visual Capture Gallery
          </h4>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {screenshot_gallery.map((item) => (
              <Link
                key={item.id}
                to={`/snapshots/${item.id}`}
                className="group rounded-xl overflow-hidden bg-[#09090B] border border-[#242429] hover:border-[#FF5500] transition-all"
              >
                <div className="h-36 overflow-hidden bg-[#0E0E11]">
                  <img
                    src={item.screenshot_url}
                    alt={item.path}
                    className="w-full h-full object-cover object-top group-hover:scale-105 transition-transform duration-300"
                  />
                </div>
                <div className="p-3">
                  <div className="text-xs font-mono text-white truncate">{item.path}</div>
                  <div className="text-[11px] text-[#63636E] mt-0.5">
                    {formatDateTime(item.captured_at)}
                  </div>
                </div>
              </Link>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
