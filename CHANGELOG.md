# Changes

## 1.0.1 (2027-01-02)
- **Part 5, putting the site online:** the script could name a wrong address, which belongs to somebody else's site, and let your login trust it. It now takes the address from Vercel, checks that your own site answers there, and removes the wrong one when you run it again. If you used 1.0.0 to put a site online, run the new script once, and do not sign in at the old address.
- The script says why a setting could not be saved, and a lost connection no longer looks like a broken site.

## 1.0.0
First public version.
