//! logsift: print the lines of a log file that contain a substring.
//!
//! No dependencies. Arguments are parsed by hand because there are four of them.

use std::env;
use std::fs::{self, File};
use std::io::{self, BufRead, BufReader, Write};
use std::path::Path;
use std::process::ExitCode;
use std::thread;
use std::time::Duration;

const USAGE: &str = "\
Usage: logsift <FILE> [OPTIONS]

Print the lines of FILE that contain a substring.

Options:
  -c, --contains <TEXT>  Keep lines that contain TEXT
  -i, --ignore-case      Match without regard to case
  -f, --follow           Keep reading as the file grows
  -h, --help             Print this help
  -V, --version          Print the version

With no --contains, logsift reads the pattern from .logsift.toml in the
current directory:

  contains = \"ERROR\"
";

/// File that can hold a default pattern, read from the working directory.
const CONFIG_FILE: &str = ".logsift.toml";

/// How often --follow checks the file for new lines.
const POLL: Duration = Duration::from_millis(200);

#[derive(Debug, PartialEq)]
struct Options {
    file: String,
    contains: Option<String>,
    ignore_case: bool,
    follow: bool,
}

#[derive(Debug, PartialEq)]
enum Command {
    Run(Options),
    Help,
    Version,
}

fn parse_args(args: &[String]) -> Result<Command, String> {
    let mut file = None;
    let mut contains = None;
    let mut ignore_case = false;
    let mut follow = false;
    let mut iter = args.iter();
    while let Some(arg) = iter.next() {
        match arg.as_str() {
            "-h" | "--help" => return Ok(Command::Help),
            "-V" | "--version" => return Ok(Command::Version),
            "-i" | "--ignore-case" => ignore_case = true,
            "-f" | "--follow" => follow = true,
            "-c" | "--contains" => {
                let value = iter.next().ok_or("--contains needs a value")?;
                contains = Some(value.clone());
            }
            other if other.starts_with('-') && other.len() > 1 => {
                return Err(format!("unknown option: {other}"));
            }
            other => {
                if file.replace(other.to_string()).is_some() {
                    return Err("only one FILE is supported".to_string());
                }
            }
        }
    }
    let file = file.ok_or("missing FILE")?;
    Ok(Command::Run(Options { file, contains, ignore_case, follow }))
}

/// Read `contains = "..."` from the config text. Other keys are ignored.
fn config_pattern(text: &str) -> Option<String> {
    for line in text.lines() {
        let line = line.trim();
        if line.starts_with('#') {
            continue;
        }
        if let Some((key, value)) = line.split_once('=') {
            if key.trim() == "contains" {
                let value = value.trim().trim_matches('"');
                if !value.is_empty() {
                    return Some(value.to_string());
                }
            }
        }
    }
    None
}

fn matches(line: &str, pattern: &str, ignore_case: bool) -> bool {
    if ignore_case {
        line.to_lowercase().contains(&pattern.to_lowercase())
    } else {
        line.contains(pattern)
    }
}

fn run(options: &Options) -> io::Result<()> {
    let pattern = match &options.contains {
        Some(pattern) => pattern.clone(),
        None => fs::read_to_string(CONFIG_FILE)
            .ok()
            .and_then(|text| config_pattern(&text))
            .ok_or_else(|| {
                io::Error::new(
                    io::ErrorKind::InvalidInput,
                    format!("no pattern: pass --contains or set contains in {CONFIG_FILE}"),
                )
            })?,
    };
    let mut reader = BufReader::new(File::open(Path::new(&options.file))?);
    let stdout = io::stdout();
    let mut out = stdout.lock();
    let mut line = String::new();
    loop {
        line.clear();
        if reader.read_line(&mut line)? == 0 {
            if !options.follow {
                return Ok(());
            }
            out.flush()?;
            thread::sleep(POLL);
            continue;
        }
        if matches(&line, &pattern, options.ignore_case) {
            out.write_all(line.as_bytes())?;
            if !line.ends_with('\n') {
                out.write_all(b"\n")?;
            }
        }
    }
}

fn main() -> ExitCode {
    let args: Vec<String> = env::args().skip(1).collect();
    match parse_args(&args) {
        Ok(Command::Help) => {
            print!("{USAGE}");
            ExitCode::SUCCESS
        }
        Ok(Command::Version) => {
            println!("logsift {}", env!("CARGO_PKG_VERSION"));
            ExitCode::SUCCESS
        }
        Ok(Command::Run(options)) => match run(&options) {
            Ok(()) => ExitCode::SUCCESS,
            // A closed pipe (`logsift app.log -c x | head`) is not a failure.
            Err(error) if error.kind() == io::ErrorKind::BrokenPipe => ExitCode::SUCCESS,
            Err(error) => {
                eprintln!("logsift: {error}");
                ExitCode::FAILURE
            }
        },
        Err(message) => {
            eprintln!("logsift: {message}\n\n{USAGE}");
            ExitCode::from(2)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn args(list: &[&str]) -> Vec<String> {
        list.iter().map(|item| item.to_string()).collect()
    }

    #[test]
    fn parses_file_and_flags() {
        let command = parse_args(&args(&["app.log", "--contains", "ERROR", "-i", "-f"])).unwrap();
        assert_eq!(
            command,
            Command::Run(Options {
                file: "app.log".into(),
                contains: Some("ERROR".into()),
                ignore_case: true,
                follow: true,
            })
        );
    }

    #[test]
    fn help_and_version_win() {
        assert_eq!(parse_args(&args(&["--help"])).unwrap(), Command::Help);
        assert_eq!(parse_args(&args(&["app.log", "-V"])).unwrap(), Command::Version);
    }

    #[test]
    fn rejects_bad_input() {
        assert!(parse_args(&args(&[])).is_err());
        assert!(parse_args(&args(&["a.log", "b.log"])).is_err());
        assert!(parse_args(&args(&["a.log", "--contains"])).is_err());
        assert!(parse_args(&args(&["a.log", "--nope"])).is_err());
    }

    #[test]
    fn reads_pattern_from_config() {
        assert_eq!(config_pattern("contains = \"ERROR\"\n"), Some("ERROR".into()));
        assert_eq!(config_pattern("# note\nother = 1\ncontains=WARN"), Some("WARN".into()));
        assert_eq!(config_pattern("contains = \"\""), None);
        assert_eq!(config_pattern(""), None);
    }

    #[test]
    fn matches_with_and_without_case() {
        assert!(matches("2024 ERROR disk full", "ERROR", false));
        assert!(!matches("2024 error disk full", "ERROR", false));
        assert!(matches("2024 error disk full", "ERROR", true));
    }
}
