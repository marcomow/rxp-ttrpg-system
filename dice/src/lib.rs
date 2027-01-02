//! The dice: a Mersenne Twister, so that the same seed always gives the same
//! game, whichever version of the engine plays it.

pub struct Dice {
    mt: [u32; 624],
    at: usize,
}

impl Dice {
    pub fn new(seed: u64) -> Self {
        let mut key = vec![seed as u32];
        if seed >> 32 != 0 {
            key.push((seed >> 32) as u32);
        }
        let mut mt = [0u32; 624];
        mt[0] = 19650218;
        for i in 1..624 {
            mt[i] = 1812433253u32.wrapping_mul(mt[i - 1] ^ (mt[i - 1] >> 30)).wrapping_add(i as u32);
        }
        let (mut i, mut j) = (1, 0);
        for _ in 0..624.max(key.len()) {
            mt[i] = (mt[i] ^ (mt[i - 1] ^ (mt[i - 1] >> 30)).wrapping_mul(1664525))
                .wrapping_add(key[j])
                .wrapping_add(j as u32);
            i += 1;
            j = (j + 1) % key.len();
            if i >= 624 {
                mt[0] = mt[623];
                i = 1;
            }
        }
        for _ in 0..623 {
            mt[i] = (mt[i] ^ (mt[i - 1] ^ (mt[i - 1] >> 30)).wrapping_mul(1566083941)).wrapping_sub(i as u32);
            i += 1;
            if i >= 624 {
                mt[0] = mt[623];
                i = 1;
            }
        }
        mt[0] = 0x8000_0000;
        Dice { mt, at: 624 }
    }

    fn next(&mut self) -> u32 {
        if self.at >= 624 {
            for k in 0..624 {
                let y = (self.mt[k] & 0x8000_0000) | (self.mt[(k + 1) % 624] & 0x7fff_ffff);
                self.mt[k] = self.mt[(k + 397) % 624] ^ (y >> 1) ^ if y & 1 == 1 { 0x9908_b0df } else { 0 };
            }
            self.at = 0;
        }
        let mut y = self.mt[self.at];
        self.at += 1;
        y ^= y >> 11;
        y ^= (y << 7) & 0x9d2c_5680;
        y ^= (y << 15) & 0xefc6_0000;
        y ^ (y >> 18)
    }

    /// From 0 up to, not including, 1.
    pub fn random(&mut self) -> f64 {
        let (a, b) = ((self.next() >> 5) as f64, (self.next() >> 6) as f64);
        (a * 67108864.0 + b) / 9007199254740992.0
    }

    /// A whole number from `a` to `b`, for building test cases.
    pub fn between(&mut self, a: i64, b: i64) -> i64 {
        a + self.die(b - a + 1) - 1
    }

    /// One die with `n` sides.
    pub fn die(&mut self, n: i64) -> i64 {
        let bits = 64 - (n as u64).leading_zeros();
        loop {
            let r = (self.next() >> (32 - bits)) as i64;
            if r < n {
                return r + 1;
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::Dice;

    #[test]
    fn always_the_same() {
        // The values every Mersenne Twister with these seeds starts with.
        assert_eq!(Dice::new(1).random(), 0.13436424411240122);
        assert_eq!(Dice::new(0).random(), 0.8444218515250481);
    }
}
