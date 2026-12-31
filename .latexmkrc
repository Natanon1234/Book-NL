# latexmk reads this file from the project folder; .vscode/settings.json passes it
# with -r for chapters compiled in their own folder.
$pdf_mode = 5; # XeLaTeX
$do_cd = 1;    # compile each file in its own folder, as editors do

# List the current chapter files first. The build scripts do this once themselves
# and set BOOKNL_INCLUDES_READY. A single chapter also compiles without the list.
unless ($ENV{BOOKNL_INCLUDES_READY}) {
  for my $root ('.', '..', '../..', '../../..') {
    my $script = "$root/scripts/generate_tex_includes.py";
    next unless -e $script;
    system("python3 \"$script\"") == 0 or system("python \"$script\"") == 0
      or warn "Could not list the chapter files; the whole book needs Python 3.\n";
    last;
  }
}

# The complete book needs more memory than TeX allows by default.
$ENV{extra_mem_top} ||= 2500000;
$ENV{extra_mem_bot} ||= 2500000;

# --------------------------------------------------
# Lwarp output fix
# Allow XeLaTeX to write project-level files such
# as ../lwarp.css when compiling from chapters/.
# --------------------------------------------------

$xelatex = 'xelatex %O %S'
    unless defined $xelatex && length $xelatex;

if ($xelatex !~ /--cnf-line=.*openout_any=r/) {
    $xelatex =~ s{(\bxelatex\b)}{$1 --cnf-line="openout_any=r"}
        or die "Cannot configure XeLaTeX output permissions\n";
}

