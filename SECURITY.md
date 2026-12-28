# Security

Use only trusted boards and a dedicated local account. The server has no user authentication. Keep it bound to 127.0.0.1. Never proxy it to a public network. Clearing site data removes the recovery copy. Downloaded files and local tool logs can remain on disk. Inspect CAD references, macros and CSV fields before opening generated files in other tools.

The application accepts JSON under a 6 MB request cap. Use boards under 5 MB. Workers use temporary directories, fixed file names, whitelisted operations, argument lists without a shell, two execution slots and a 120 second deadline. Linux worker limits include 100 CPU seconds soft per process, 64 MB per file and 6 GiB data space. Freerouting has a 1 GiB heap and setup disables analytics. Its Linux launcher denies connection and message syscalls using libseccomp. No application design upload or archive extraction endpoint exists.

The limits do not confine native CAD parsers or provide a hostile-file sandbox. External references, embedded data, resource exhaustion and local processes remain risks. Never run as administrator. Use a disposable offline VM when reviewing third-party files. Report vulnerabilities privately using GitHub private reporting if available, otherwise request a private channel from the maintainer. Exclude designs and exploit details from public tickets.
