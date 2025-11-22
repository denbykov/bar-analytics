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

### Log

Replay is just a replication of the network queue from the game according to the [official source](https://recoilengine.org/articles/netcode-overview/#replays-and-saves). It means that in order to get the data required to perform analysis the replay should be replayed in the actual game.

It means that game has to be run to perform the analysis, which limits analysis speed significantly. Luckily, the game has a headless version that promises the same behaviour while saving resources on rendering. [source](https://recoilengine.org/docs/guides/getting-started/headless-and-dedicated/)

The game engine is located under the folloing dirrectory: BAR\Beyond-All-Reason\data\engine\recoil_2025.04.08.

To run the game use following command in the game engine dir `.\spring.exe --write-dir D:\Games\BAR\Beyond-All-Reason\data _script.txt`. To specify the replay set??? [source](https://neek-sss.gitlab.io/yarsh-technologies-blog/posts/data_from_running_replay/)

