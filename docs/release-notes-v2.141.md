# v2.141.0 - Understanding connection problems

The [public site](https://goldsrcops.com/play?lang=en) now counts clicks on the play guide and Steam
links, successful copies of the console command or invitation, and opens
of the troubleshooting tips. The reports contain a single action code.
They omit the command, invitation link and visitor identity. These totals
cannot tell us whether someone joined the game.

The controls continue to work if reporting is unavailable.
Other deployments start with collection off. Check the
[proxy filters](observability.md#public-play-actions) before enabling it.
Game rules and server settings stay the same.

[Verification and limits](v2.141-play-actions.md)
