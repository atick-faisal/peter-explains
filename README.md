## **`peter`: Your Linux Command Translator (Peter Griffin Edition)**

![Banner](https://raw.githubusercontent.com/atick-faisal/peter-explains/main/docs/assets/banner.png)

Hey Lois, ever wanted to understand those geeky Linux commands but were afraid you'd end up more confused than a monkey trying to do its taxes? Well, fear no more! `peter` is here to break down those brainy terminal things in a way even I can understand (well, mostly).

![Demo](https://raw.githubusercontent.com/atick-faisal/peter-explains/main/docs/assets/demo.gif)

### **How the Heck Does This Work?**

1. **You type somethin' like:** `peter ls` or `peter "grep hello world.txt"`
2. **I whip out my trusty AI translator from OpenRouter:** This thing's smarter than Stewie after a bowl of spinach, and it'll turn that boring command into a hilarious hot mess of an explanation.
3. **You laugh (or groan), but hey, at least you learn somethin':** Maybe you'll actually remember what those commands do instead of just blindly copying stuff from the internet like a parrot.

### **Gettin' Started (For Dummies Like Me)** <img src="https://raw.githubusercontent.com/atick-faisal/peter-explains/main/docs/assets/apikey.png" alt="Whatever" width="250" align="right" role="img">

1. **Make sure you got that pip thing installed:** You know, for downloading packages and stuff.
2. **Use pip to install this amazingness:** 
    ``` bash
     $ pip install peter-explains
    ```
3. **Set the API Key:** Get one o those for free from [here](https://openrouter.ai/keys). Then run:
    ``` bash
     $ peter --api <YOUR_API_KEY> 
     $ peter --api <YOUR_CORRECT_API_KEY>
    ```
4. **Boom! Unleash the Peter:** Try something like `peter grep`. Just don't ask me to explain it – that's the AI's job.
5. **Too Slow?** I know. This thing can be slow at first. But try running the same command again. See that? That's the magic of cache.

> [!TIP] 
> Confused about what a fancy-ass command does? Put em inside `" "` after peter. I'll handle the rest.
> ``` bash
> $ peter "find . -name "node_modules" -type d -prune -exec rm -rf '{}' +"
> ```

> [!TIP]
> Been usin' me since the Google days? Your old key's deader than my diet. Upgrade me, then get a free key from [OpenRouter](https://openrouter.ai/keys):
> ``` bash
> $ pip install --upgrade peter-explains
> $ peter --api <YOUR_API_KEY>
> ```

> [!TIP]
> Too fancy for my free models? Set `PETER_MODEL` to [pick your own](https://atick.dev/peter-explains/usage/).

> [!WARNING]
> ### Retep is gonna ruin your day if you try to use it without the API KEY
> 
>     Don't worry. Meg's here to help. You need a FREE OpenRouter API KEY. Starts with `sk-or-v1-`.
> 
>     - Get yours from here: [https://openrouter.ai/keys](https://openrouter.ai/keys)
>     - Save the `API KEY` to your Environment by running the following:
> 
>       $ peter --api <YOUR_API_KEY> 

> [!TIP]
> If yo dumbass scews up setting the API key, run the following to delete and try setting it up again. 
> ``` bash
> $ peter --delete-api
> ```

### Help

Run the following for help. Probally won't help.
``` bash
  $ peter --help
```
Need more?

<p align="center">
    <a href="http://atick.dev/peter-explains/">
    <img src="https://raw.githubusercontent.com/atick-faisal/peter-explains/main/docs/assets/docs.png" alt="Button description" width="400" role="img">
    </a>
</p>

### **For the Brainiacs (a.k.a. Potential Contributors)**

Hey Meg, turns out even _I_ can't make this thing perfect on my own. If you're the type who knows their way around Python and AI, feel free to poke around the code and make it even funnier (or, dare I say, _educational_).

``` bash
$ git clone https://github.com/atick-faisal/peter-explains
$ cd peter-explains
$ uv sync --all-extras --dev
```

> [!NOTE]
> Make sure you test your crap before making a PR. I ain't got time for yo buggy code.
> Run the tests like this (no API key needed, OpenRouter is faked):
> ```bash
> $ uv run pytest
> ```
> Wanna poke the real OpenRouter? That one needs a key and eats your quota:
> ```bash
> $ OPENROUTER_API_KEY=<YOUR_API_KEY> uv run pytest -m live
> ```
> Don't forget to check your linting before pushing:
> ```bash
> $ uv tool run ruff check
> ```



### **Disclaimer** <img src="https://raw.githubusercontent.com/atick-faisal/peter-explains/main/docs/assets/meg.png" alt="Whatever" width="150" height="150" align="left" role="img">

I ain't responsible if this tool makes you dumber, offends your delicate sensibilities, or causes your computer to explode. Use at your own risk, and remember: laughter is the best medicine... unless you're choking on a hot dog. Then you probably need a doctor.

**Let me know if you want me to make it even more absurd or add specific installation instructions based on your project setup!**
