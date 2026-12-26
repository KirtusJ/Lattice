//! Independently receive the fixed grid of observations from Python.
//! A Splendida state is the two-bit projection (mismatch, missing canon).
//! The local obligation covers every concrete row projecting to that state.
#![forbid(unsafe_code)]
use splendida::invariant::{check, explore, Next, Rejection};
use std::io::{self, Read};

type Row = [u8; 28];
type Rule = Result<Next<u8>, &'static str>;
const CERT: &[u8] = &[0, 1, 2, 3];

fn receive(text: &str) -> Result<Vec<Row>, &'static str> {
    let mut rows: Vec<Row> = Vec::new();
    for line in text.lines() {
        let data = line
            .split_ascii_whitespace()
            .map(|word| word.parse::<u8>().map_err(|_| "not a byte"))
            .collect::<Result<Vec<_>, _>>()?;
        rows.push(data.try_into().map_err(|_| "row length")?);
    }
    // Independent, canonical mixed-radix enumeration. Repetition cannot
    // substitute for an omitted case even if the count is correct.
    if rows.len() != 864 {
        return Err("row count");
    }
    for (i, row) in rows.iter().enumerate() {
        let expected = [
            i / 432,
            i / 144 % 3,
            i / 48 % 3 + 1,
            i / 16 % 3 + 1,
            i / 8 % 2,
            i % 8 + 1,
        ];
        if row[..6] != expected.map(|x| x as u8) {
            return Err("input coverage");
        }
    }
    Ok(rows)
}

fn state(pin: u8, head: u8, chosen: u8) -> u8 {
    u8::from(pin != head) + 2 * u8::from(chosen == 0)
}

fn status(role: u8, pin: u8, head: u8, chosen: u8, version: u8) -> [u8; 7] {
    let drift = if pin < head || head < pin {
        1 + u8::from(role == 2)
    } else {
        0
    };
    let risk = u8::from(chosen == 0 || drift > 0);
    [role, pin, head, chosen, drift, risk, version]
}

// Recheck actual readings, lock and accepted flag before constructing
// the successor set. A failed inspection must never masquerade as Stop.
fn inspect(rows: &[Row], at: u8) -> Rule {
    if at >= 4 {
        return Err("invalid state");
    }
    let mut outgoing = [false; 4];
    for row in rows {
        let [same, role, pin, head, chosen, event, accepted, ..] = *row;
        if state(pin, head, chosen) != at {
            continue;
        }
        let source = if same == 1 { head } else { 1 };
        if row[7..14] != status(role, pin, head, chosen, source) {
            return Err("before reading");
        }
        if row[21..] != row[7..14] {
            return Err("changed lock");
        }
        let can_repair = chosen == 1 && pin != head;
        if accepted != u8::from(event != 6 || can_repair) {
            return Err("acceptance");
        }
        let mut next_pin = pin;
        let mut next_head = head;
        let mut next_chosen = chosen;
        let mut next_source = source;
        match event {
            1..=3 => next_head = event,
            4 | 5 => next_chosen = event - 4,
            6 if can_repair => {
                if same == 1 {
                    next_head = 4;
                }
                next_pin = next_head;
                next_source += 1;
            }
            6 | 8 => {}
            7 => next_head = 4,
            _ => return Err("action"),
        }
        if same == 1 {
            next_source = next_head;
        }
        if row[14..21] != status(role, next_pin, next_head, next_chosen, next_source) {
            return Err("after reading");
        }
        let next = state(row[15], row[16], row[17]);
        if at != next {
            outgoing[next as usize] = true;
        }
    }
    // Every non-stuttering transition in the submitted traces must be
    // covered. Also require witnesses of BOTH independent bit flips.
    for to in 0..4 {
        if outgoing[to as usize] != (to == at ^ 1 || to == at ^ 2) {
            return Err("transition coverage");
        }
    }
    Ok(Next::Both(at ^ 1, at ^ 2))
}

fn replay(rows: &[Row]) {
    let mut buffer = [0; 4];
    for group in rows.chunks_exact(144) {
        let step = |s| inspect(group, s);
        let found = explore(0, &mut buffer, step).expect("explore");
        assert_eq!(found, CERT);
        assert_eq!(check(0, CERT, step), Ok(()));
        // State 3 witnesses disagreement with a non-canonical dependency.
        assert_eq!(
            check(0, &CERT[..3], step),
            Err(Rejection::MissingEdge { from: 1, to: 3 })
        );
        assert_eq!(check(0, &CERT[1..], step), Err(Rejection::MissingStart));
    }
}

// These controls target the receiver itself rather than the production code.
fn controls(rows: &[Row]) {
    let mut mutated = rows.to_vec();
    let i = mutated
        .iter()
        .position(|row| row[..6] == [0, 2, 3, 1, 1, 6])
        .unwrap();
    for (column, wrong, reason) in [
        (6, 0, "acceptance"),
        (11, 0, "before reading"),
        (14, 1, "after reading"),
        (22, 1, "changed lock"),
    ] {
        mutated[i] = rows[i];
        assert_ne!(mutated[i][column], wrong);
        mutated[i][column] = wrong;
        assert_eq!(
            check(0, CERT, |s| inspect(&mutated, s)),
            Err(Rejection::Local { at: 1, reason })
        );
    }
    let removed: Vec<Row> = rows
        .iter()
        .copied()
        .filter(|r| r[5] != 4) // no way to unset canon
        .collect();
    assert_eq!(
        check(0, CERT, |s| inspect(&removed, s)),
        Err(Rejection::Local {
            at: 0,
            reason: "transition coverage"
        })
    );
}

fn main() {
    let mut text = String::new();
    io::stdin().read_to_string(&mut text).expect("read evidence");
    let rows = receive(&text).expect("valid observation grid");
    replay(&rows);
    controls(&rows);
    println!("Splendida checked 6 graphs × 4 states over 864 real transitions");
    println!("Rejected missing start, missing state, wrong acceptance, drift, role, lock and canon branch");
}
