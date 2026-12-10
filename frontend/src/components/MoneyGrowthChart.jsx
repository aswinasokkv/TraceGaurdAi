import React, { useEffect, useMemo, useState } from 'react';
import { TrendingUp } from 'lucide-react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

const RANGE_SERIES = {
  '1D': [
    { t: '09:30', v: 91210 },
    { t: '10:30', v: 91380 },
    { t: '11:30', v: 91320 },
    { t: '12:30', v: 91590 },
    { t: '13:30', v: 91740 },
    { t: '14:30', v: 91920 },
    { t: '15:30', v: 92142 },
  ],
  '1W': [
    { t: 'Mon', v: 88400 },
    { t: 'Tue', v: 89150 },
    { t: 'Wed', v: 89020 },
    { t: 'Thu', v: 90180 },
    { t: 'Fri', v: 91040 },
    { t: 'Sat', v: 91680 },
    { t: 'Sun', v: 92142 },
  ],
  '1M': [
    { t: 'Wk 1', v: 81400 },
    { t: 'Wk 2', v: 84250 },
    { t: 'Wk 3', v: 86900 },
    { t: 'Wk 4', v: 89600 },
    { t: 'Now', v: 92142 },
  ],
  '1Y': [
    { t: 'May', v: 64200 },
    { t: 'Jul', v: 69800 },
    { t: 'Sep', v: 74500 },
    { t: 'Nov', v: 79900 },
    { t: 'Jan', v: 85600 },
    { t: 'Mar', v: 89400 },
    { t: 'Apr', v: 92142 },
  ],
};

export default function MoneyGrowthChart({
  title = 'Money Value & Market Growth',
  subtitle = 'Live compounding treasury & index equity curve',
  multiplier = 1,
  compact = false,
}) {
  const [range, setRange] = useState('1M');
  const [liveTick, setLiveTick] = useState(0);

  // Subtle upward live market ticks every 2.8s
  useEffect(() => {
    const id = window.setInterval(() => {
      setLiveTick((prev) => +(prev + 12.4 + Math.random() * 18.5).toFixed(2));
    }, 2800);
    return () => window.clearInterval(id);
  }, []);

  const data = useMemo(() => {
    const base = RANGE_SERIES[range] || RANGE_SERIES['1M'];
    return base.map((pt, idx) => ({
      t: pt.t,
      v: Number(
        (pt.v * multiplier + (idx === base.length - 1 ? liveTick * multiplier : 0)).toFixed(2)
      ),
    }));
  }, [range, multiplier, liveTick]);

  const startVal = data[0]?.v || 0;
  const endVal = data[data.length - 1]?.v || 0;
  const diff = endVal - startVal;
  const pct = startVal > 0 ? (diff / startVal) * 100 : 0;

  return (
    <section className="bank-card rounded-[28px] p-6 sm:p-7 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-full bg-[#b4f15f]/45 text-[#103b1d] flex items-center justify-center shrink-0">
            <TrendingUp className="w-5 h-5 animate-gentle-pulse" />
          </div>
          <div>
            <div className="flex items-center gap-2 text-xs font-medium text-slate-400">
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-ping" />
              <span>{subtitle}</span>
            </div>
            <h2 className="text-base sm:text-lg font-semibold text-slate-900">{title}</h2>
          </div>
        </div>

        <div className="inline-flex items-center p-1 rounded-full bg-slate-100 border border-slate-200/80">
          {Object.keys(RANGE_SERIES).map((r) => (
            <button
              key={r}
              type="button"
              onClick={() => setRange(r)}
              className={`px-3 py-1 rounded-full text-xs font-semibold transition cursor-pointer ${
                range === r
                  ? 'bg-[#b4f15f] text-slate-900 shadow-2xs'
                  : 'text-slate-500 hover:text-slate-900'
              }`}
            >
              {r}
            </button>
          ))}
        </div>
      </div>

      <div className="flex flex-wrap items-baseline gap-3">
        <span className="text-3xl sm:text-4xl font-semibold tracking-tight text-slate-950 tabular-nums">
          ${endVal.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
        </span>
        <span className="px-3 py-1 rounded-full bg-[#b4f15f]/60 text-[#103b1d] text-xs font-semibold tabular-nums">
          ▲ +${diff.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })} (+
          {pct.toFixed(2)}%)
        </span>
      </div>

      <div className={compact ? 'h-44 w-full' : 'h-60 w-full'}>
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 6, right: 8, left: 0, bottom: 0 }}>
            <defs>
              <linearGradient id="stockLimeGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#a8ed57" stopOpacity={0.6} />
                <stop offset="100%" stopColor="#a8ed57" stopOpacity={0.03} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
            <XAxis
              dataKey="t"
              stroke="#94a3b8"
              fontSize={11}
              tickLine={false}
              axisLine={false}
            />
            <YAxis
              hide
              domain={['dataMin - 1500', 'dataMax + 1200']}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: '#103b1d',
                border: 'none',
                borderRadius: '14px',
                color: '#ffffff',
                fontSize: '12px',
              }}
              itemStyle={{ color: '#b4f15f', fontWeight: 600 }}
              labelStyle={{ color: '#cbd5e1', marginBottom: '2px' }}
              formatter={(value) => [
                `$${Number(value).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`,
                'Money Value',
              ]}
            />
            <Area
              type="monotone"
              dataKey="v"
              stroke="#103b1d"
              strokeWidth={2.75}
              fill="url(#stockLimeGrad)"
              activeDot={{ r: 5, fill: '#b4f15f', stroke: '#103b1d', strokeWidth: 2 }}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
