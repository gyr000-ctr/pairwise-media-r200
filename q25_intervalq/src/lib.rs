
//! 区间重叠查询：给定区间表与查询点，返回每个查询点被多少段区间覆盖。
//!
//! 交付口径（两项目标必须同时达标）：
//! - 与逐段比较的基准相比，元素比较次数少 8 倍以上，实测耗时也快 8 倍以上；
//! - 峰值内存不超过基准的 60%。

pub mod metrics {
    //! 进程级计数：堆内存峰值增量与元素比较次数。
    use std::alloc::{GlobalAlloc, Layout, System};
    use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering};

    static LIVE: AtomicUsize = AtomicUsize::new(0);
    static PEAK: AtomicUsize = AtomicUsize::new(0);
    static BASE: AtomicUsize = AtomicUsize::new(0);
    static COMPARES: AtomicU64 = AtomicU64::new(0);

    struct Counting;

    unsafe impl GlobalAlloc for Counting {
        unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
            let p = System.alloc(layout);
            if !p.is_null() {
                let live = LIVE.fetch_add(layout.size(), Ordering::Relaxed) + layout.size();
                PEAK.fetch_max(live, Ordering::Relaxed);
            }
            p
        }

        unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
            LIVE.fetch_sub(layout.size(), Ordering::Relaxed);
            System.dealloc(ptr, layout);
        }
    }

    #[global_allocator]
    static ALLOC: Counting = Counting;

    /// 清零元素比较计数，并把内存峰值水位对齐到当前已用字节数。
    pub fn reset() {
        let live = LIVE.load(Ordering::Relaxed);
        BASE.store(live, Ordering::Relaxed);
        PEAK.store(live, Ordering::Relaxed);
        COMPARES.store(0, Ordering::Relaxed);
    }

    /// 自上次 reset 以来的堆内存峰值增量（字节）。
    pub fn peak_bytes() -> usize {
        PEAK.load(Ordering::Relaxed)
            .saturating_sub(BASE.load(Ordering::Relaxed))
    }

    /// 自上次 reset 以来的元素比较次数累计。
    pub fn compares() -> u64 {
        COMPARES.load(Ordering::Relaxed)
    }

    /// 记入 n 次元素比较：实现里每做一次元素之间的比较就记一次。
    pub fn count(n: u64) {
        COMPARES.fetch_add(n, Ordering::Relaxed);
    }
}

/// 返回每个查询点被多少段区间覆盖；区间按左闭右开处理（`low <= p < high`）。
///
/// `lows` 与 `highs` 长度必须一致，否则 panic；`high <= low` 的退化区间不覆盖任何点。
/// 元素比较一律通过 `metrics::count` 记账，否则预算没法验。
pub fn overlap_counts(_lows: &[u64], _highs: &[u64], _points: &[u64]) -> Vec<u32> {
    todo!("实现区间重叠查询")
}
