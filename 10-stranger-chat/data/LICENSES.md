# Data sources and licences

`messages.csv` is built by `prepare_data.py` from five public datasets. Only messages up to
200 characters are kept, links and @usernames are removed, and some sources are sampled so that
no single writing style dominates a label.

| Source | Messages used | Labels | Licence |
|---|---:|---|---|
| [Jigsaw Toxic Comment Classification](https://huggingface.co/datasets/OxAISH-AL-LLM/wiki_toxic): Wikipedia talk-page comments | 23,439 | Safe / Abusive | Labels CC0; comment text CC BY-SA 3.0 (Wikipedia) |
| [Hate speech and offensive language](https://github.com/t-davidson/hate-speech-and-offensive-language) (Davidson et al., 2017): tweets | 12,099 | Safe / Abusive | MIT |
| [Topical-Chat](https://github.com/alexa/Topical-Chat) (Amazon, 2019): people chatting casually | 10,000 | Safe | CDLA-Sharing 1.0 |
| [SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms+spam+collection) (Almeida & Hidalgo, 2011) | 5,060 | Safe / Spam | CC BY 4.0 |
| [YouTube Spam Collection](https://archive.ics.uci.edu/dataset/380/youtube+spam+collection) (Alberto et al., 2015): comments | 1,493 | Safe / Spam | CC BY 4.0 |

Because `messages.csv` contains Wikipedia text and Topical-Chat data, it is shared under the same
terms: CC BY-SA 3.0 for the Wikipedia comments and CDLA-Sharing 1.0 for the Topical-Chat messages.

The training data includes offensive language, because the model has to learn what abuse looks like.

`chat_probe.csv` was written by hand for this project, to test the model on messages that look like
real chat. It is used only for evaluation, never for training.
