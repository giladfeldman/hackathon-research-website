# Changes

## 1.0.1 (2027-01-02)
- **Part 5, putting the site online:** the script could name a wrong address, which belongs to somebody else's site, and let your login trust it. It now takes the address from Vercel and asks Vercel whether it is yours.
- If you put a site online with 1.0.0: do not sign in at the address it named before you have checked it. Run the new script to its end, with the same name and `--reuse`; it takes a wrong address of that kind out of your login.
- The script no longer takes over a project of yours that happens to have the same name, asks when you belong to several Neon organizations, and stops when a list cannot be read instead of starting anew. When it stops, it says why.

## 1.0.0
First public version.
