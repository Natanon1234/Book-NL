# List the current chapter files before compiling, so a plain "latexmk" run works.
# The build scripts do this once themselves and set BOOKNL_INCLUDES_READY.
unless ($ENV{BOOKNL_INCLUDES_READY}) {
  my $script = 'scripts/generate_tex_includes.py';
  system("python3 $script") == 0 or system("python $script") == 0
    or die "Could not list the chapter files. Is Python 3 installed?\n";
}

# The complete book needs more memory than TeX allows by default.
$ENV{extra_mem_top} ||= 2500000;
$ENV{extra_mem_bot} ||= 2500000;
