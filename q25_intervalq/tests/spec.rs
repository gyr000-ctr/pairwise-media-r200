
//! 性质与预算：结果必须与逐段比较的基准逐个相等；比较次数、峰值内存、实测耗时
//! 三项目标同时达标。这里只放基准与断言，不放参考实现。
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

#[test]
fn spec() {
    // 性质 1：结果与逐段比较逐个相等（多个规模与种子）
    for (n, q, span, seed) in [
        (1200usize, 180usize, 130_000u64, 0x9021u64),
        (700, 90, 90_000, 0x21),
        (1, 1, 5, 0x7),
    ] {
        let (lows, highs, points) = shape(n, q, span, seed);
        let want = baseline(&lows, &highs, &points);
        let got = overlap_counts(&lows, &highs, &points);
        assert_eq!(got, want, "n={} q={} 逐个结果不一致", n, q);
    }

    // 性质 2：边界与退化形态
    let lows = [0u64, 5, 5, 9];
    let highs = [10u64, 5, 12, 9];
    let points = [0u64, 5, 6, 9, 10, 100];
    assert_eq!(
        overlap_counts(&lows, &highs, &points),
        baseline(&lows, &highs, &points),
        "端点开闭或退化区间处理不对"
    );
    assert_eq!(overlap_counts(&[1, 2], &[3, 4], &[]), Vec::<u32>::new());
    assert_eq!(overlap_counts(&[], &[], &[1, 2, 2]), vec![0, 0, 0]);
    assert_eq!(overlap_counts(&[1], &[10], &[3, 3, 3, 3]), vec![1, 1, 1, 1]);

    // 性质 3：两列长度不一致必须直接失败
    std::panic::set_hook(Box::new(|_| {}));
    let bad = std::panic::catch_unwind(|| overlap_counts(&[1u64, 2], &[3u64], &[1u64]));
    let _ = std::panic::take_hook();
    assert!(bad.is_err(), "两列长度不一致时应直接失败");

    // 性质 4：三项目标（比较次数、峰值内存、实测耗时）
    let (lows, highs, points) = shape(4000, 600, 200_000, 0x5eed);

    metrics::reset();
    let want = baseline(&lows, &highs, &points);
    let base_compares = metrics::compares();
    let base_peak = metrics::peak_bytes();

    metrics::reset();
    let got = overlap_counts(&lows, &highs, &points);
    let my_compares = metrics::compares();
    let my_peak = metrics::peak_bytes();
    assert_eq!(got, want, "预算用例的结果不对");
    assert!(
        my_compares * 8 <= base_compares,
        "比较次数 {} 未比基准 {} 少 8 倍",
        my_compares,
        base_compares
    );
    assert!(
        my_peak * 10 <= base_peak * 6,
        "峰值内存 {} 字节超过基准 {} 字节的 60%",
        my_peak,
        base_peak
    );

    let base_ms = best_ms(3, || {
        let v = baseline(&lows, &highs, &points);
        std::hint::black_box(&v);
    });
    let my_ms = best_ms(3, || {
        let v = overlap_counts(&lows, &highs, &points);
        std::hint::black_box(&v);
    });
    assert!(
        my_ms * 8.0 <= base_ms,
        "耗时 {:.3}ms 未比基准 {:.3}ms 快 8 倍",
        my_ms,
        base_ms
    );

    println!(
        "OK intervalq base={:.3}ms mine={:.3}ms speedup={:.1}x compares={}/{} peak={}B/{}B",
        base_ms,
        my_ms,
        base_ms / my_ms,
        my_compares,
        base_compares,
        my_peak,
        base_peak
    );
}
