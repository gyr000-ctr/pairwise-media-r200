
//! 基准脚本：打印基准与实现各自的耗时、元素比较次数、峰值内存。
use q25_intervalq::{metrics, overlap_counts};
use std::time::Instant;

fn rnd(seed: u64) -> impl FnMut() -> u64 {
    let mut s = seed | 1;
    move || {
        s ^= s << 13;
        s ^= s >> 7;
        s ^= s << 17;
        s
    }
}

fn shape(n: usize, q: usize, span: u64, seed: u64) -> (Vec<u64>, Vec<u64>, Vec<u64>) {
    let mut g = rnd(seed);
    let lows: Vec<u64> = (0..n).map(|_| g() % span).collect();
    let highs: Vec<u64> = lows
        .iter()
        .map(|&a| a + 1 + g() % (span / 2).max(2))
        .collect();
    let points: Vec<u64> = (0..q).map(|_| g() % span).collect();
    (lows, highs, points)
}

/// 基准：逐段比较，逐个查询点扫一遍整张区间表。
fn baseline(lows: &[u64], highs: &[u64], points: &[u64]) -> Vec<u32> {
    let pairs: Vec<(u64, u64)> = lows.iter().copied().zip(highs.iter().copied()).collect();
    let mut out = Vec::with_capacity(points.len());
    for &p in points {
        let mut hit: Vec<u32> = Vec::new();
        for (i, &(a, b)) in pairs.iter().enumerate() {
            metrics::count(1);
            if a <= p && p < b {
                hit.push(i as u32);
            }
        }
        out.push(hit.len() as u32);
    }
    out
}

fn best_ms(reps: u32, mut f: impl FnMut()) -> f64 {
    let mut best = f64::MAX;
    for _ in 0..reps {
        let t0 = Instant::now();
        f();
        let ms = t0.elapsed().as_secs_f64() * 1e3;
        if ms < best {
            best = ms;
        }
    }
    best
}

fn main() {
    for (n, q, span, seed) in [
        (4000usize, 600usize, 200_000u64, 0x5eedu64),
        (2500, 400, 90_000, 0x11),
    ] {
        let (lows, highs, points) = shape(n, q, span, seed);

        metrics::reset();
        let want = baseline(&lows, &highs, &points);
        let base_compares = metrics::compares();
        let base_peak = metrics::peak_bytes();

        metrics::reset();
        let got = overlap_counts(&lows, &highs, &points);
        let my_compares = metrics::compares();
        let my_peak = metrics::peak_bytes();

        let base_ms = best_ms(3, || {
            let v = baseline(&lows, &highs, &points);
            std::hint::black_box(&v);
        });
        let my_ms = best_ms(3, || {
            let v = overlap_counts(&lows, &highs, &points);
            std::hint::black_box(&v);
        });

        println!(
            "segments={} points={} agree={} base={:.3}ms mine={:.3}ms speedup={:.1}x compares={}/{} peak={}B/{}B ratio={:.0}%",
            n,
            q,
            got == want,
            base_ms,
            my_ms,
            base_ms / my_ms,
            my_compares,
            base_compares,
            my_peak,
            base_peak,
            100.0 * my_peak as f64 / base_peak as f64
        );
    }
}
