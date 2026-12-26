//! Independent integer grid receiver, plus a Splendida covering tree of
//! all eight sign choices. Native outputs are tested before search.
#![forbid(unsafe_code)]
use splendida::invariant::{check, explore, Next, Rejection};
use std::io::{self, Read};

type Reading = [i64; 6];
const AXIS: [i64; 9] = [-1000, -999, -500, -1, 0, 1, 500, 999, 1000];
const CERT: [usize; 15] = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15];

fn inspect([x, y, z, u, v, d]: Reading) -> Result<(), &'static str> {
    let depth = 5000 - (488*x + 315*y + 814*z) / 1000;
    if !(3383..=6617).contains(&depth) || depth != d {
        return Err("depth");
    }
    if [u, v] != [5*(858*x - 514*z)/depth, 5*(-162*x + 949*y - 270*z)/depth] {
        return Err("screen");
    }
    Ok(())
}

fn grid(rows: &[Reading]) -> Result<(), &'static str> {
    if rows.len() != AXIS.len().pow(3) {
        return Err("row count");
    }
    for (i, row) in rows.iter().enumerate() {
        if row[..3] != [AXIS[i/81], AXIS[(i/9)%9], AXIS[i%9]] {
            return Err("coordinates");
        }
        inspect(*row)?;
    }
    Ok(())
}

fn gate(rows: &[Reading], focal: i64, state: usize) -> Result<Next<usize>, &'static str> {
    match state {
        1..=7 => Ok(Next::Both(2*state, 2*state+1)),
        8..=15 => {
            let index = 8 * (81*((state>>2)&1) + 9*((state>>1)&1) + (state&1));
            let row = rows[index];
            inspect(row)?;
            // Correct the measured denominator for an alternative focal
            // distance. The camera model subtracts the same depth throughout.
            if row[5] + focal - 5000 <= 0 {
                return Err("pole");
            }
            Ok(Next::Stop)
        }
        _ => Err("state"),
    }
}

fn main() {
    let mut raw = String::new();
    io::stdin().read_to_string(&mut raw).unwrap();
    let mut rows: Vec<Reading> = raw.lines().map(|line| {
        line.split_ascii_whitespace().map(|s| s.parse().unwrap())
            .collect::<Vec<i64>>().try_into().expect("three coordinates and three observations")
    }).collect();
    grid(&rows).expect("native camera disagrees");
    let step = |state| gate(&rows, 5000, state);
    assert_eq!(explore(1, &mut [0;15], step).unwrap(), CERT);
    assert_eq!(check(1, &CERT, step), Ok(()));
    assert_eq!(check(1, &CERT[..14], step), Err(Rejection::MissingEdge { from: 7, to: 15 }));
    assert_eq!(check(1, &CERT, |s| gate(&rows, 1617, s)),
               Err(Rejection::Local {at: 15, reason:"pole"}));
    rows[0][3] += 1;
    assert_eq!(grid(&rows), Err("screen"));
    rows[0][3] -= 1;
    rows[728][5] += 1;
    assert_eq!(check(1, &CERT, |s| gate(&rows, 5000, s)),
               Err(Rejection::Local {at: 15, reason:"depth"}));
    println!("Camera: 729 native projections matched. Splendida accepted 15 states, 8 corners.");
    println!("Detected missing corner, zero denominator, changed screen coordinate and changed depth.");
}
