# Development notes

## Research

### Usefull sources

<!-- --- | --- | -->
| Link | Description |
| - | - |
| [link](https://recoilengine.org/docs/guides/getting-started/headless-and-dedicated/) | Recoil engine official page |
| [link](https://github.com/jorisvddonk/bar-replay-analyzer?tab=readme-ov-file) | Bar replay analyzer by jorisvddonk |
| [link](https://neek-sss.gitlab.io/yarsh-technologies-blog/posts/) | Blog about ai development for the BAR |
| [link](https://github.com/dansan/spring-replay-site) | spring-replay-site project |
| [link](https://github.com/DrChinny/BAR-Widgets/blob/main/widgets%20guide.md) | BAR widgets wiki page |
| [link](https://github.com/beyond-all-reason/RecoilEngine/blob/af288d81580b203c199f69f8c69268d16703da5d/rts/System/LoadSave/demofile.h#L53) | Demo file header definition |
| [link](https://github.com/beyond-all-reason/RecoilEngine/blob/49e2613a8d11ab4061629b1ccc4ccba0cd5fd942/rts/Lua/LuaSyncedRead.cpp#L158) | Recoil lua C bindings |

### Log

Replay is just a replication of the network queue from the game according to the [official source](https://recoilengine.org/articles/netcode-overview/#replays-and-saves). It means that in order to get the data required to perform analysis the replay should be replayed in the actual game.

It means that game has to be run to perform the analysis, which limits analysis speed significantly. Luckily, the game has a headless version that promises the same behaviour while saving resources on rendering. [source](https://recoilengine.org/docs/guides/getting-started/headless-and-dedicated/)

The game engine is located under the folloing dirrectory: BAR\Beyond-All-Reason\data\engine\recoil_2025.04.08.

To run the game use following command in the game engine dir `.\spring.exe --write-dir D:\Games\BAR\Beyond-All-Reason\data _script.txt`. To specify the replay set??? [source](https://neek-sss.gitlab.io/yarsh-technologies-blog/posts/data_from_running_replay/)

To start the game simulation of particular replay script file has to be edited to point to the demofile like in the following example. Ideally use a separate script file(original will be overwritten by the game):

```
[game]
{
demofile=demos\2025-11-12_20-25-47-872_Supreme Isthmus v2_2025.04.08.sdfz;
}
```

#### Widgets

Unfortunately, the widget system in bar is quite janky and not documented enough. Namely, the "Custom" menu tab where you should enable widgets from is not present by default, and is only appears if you have a valid custom widget in the correct directory. The system does not recongize some older widgets and you have no notification as a player, potentially you can find some logs indicating the problem.

##### Enabling widgets 1

As of now the only way to enable widgets for the headless engine version is to enable them via the UI first, and then run the headless game. There should be some kind of config somewhere where widgets can be enabled from, though.  

Logs about widget loading failures could be found in the launcher.log

##### Enabling widgets 2

It looks like LuaUI/Config contains widget configurations, including which ones are actually enabled. I do not want to figure out how to use it for now, so will just copy my "hot" config
