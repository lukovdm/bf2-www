// Easter egg: click a white box 10 times quickly and the fin of a land shark
// swims along its top edge, as if the shark is hiding behind the box, while
// the Jaws theme plays.
(function () {
    var CLICKS_NEEDED = 10;
    var MAX_PAUSE_MS = 1500; // the count resets after a pause longer than this
    var FALLBACK_DURATION_MS = 10000; // used when the audio duration is unknown
    var FIN_WIDTH = 0.1; // fraction of the box width
    var POP_MS = 700; // how long the fin takes to pop up and to sink
    var FIN_RATIO = 28.470833 / 30.504972; // height / width of landshark.svg
    var MIN_BOX_WIDTH = 80; // ignore tiny white things such as badges
    var IGNORE = "a, button, input, select, textarea, label, summary, iframe, [role=button]";

    var script = document.currentScript;
    var imageUrl = script.dataset.image;
    var soundUrl = script.dataset.sound;

    var count = 0;
    var lastClick = 0;
    var lastBox = null;
    var running = false;
    var audio = null;

    function isWhite(element) {
        var match = getComputedStyle(element).backgroundColor.match(/[\d.]+/g);
        if (!match) {
            return false;
        }
        var alpha = match.length > 3 ? parseFloat(match[3]) : 1;
        return alpha === 1 && match[0] >= 240 && match[1] >= 240 && match[2] >= 240;
    }

    // The nearest white box around the clicked element.
    function whiteBox(element) {
        for (; element && element !== document.body; element = element.parentElement) {
            if (isWhite(element) && element.offsetWidth >= MIN_BOX_WIDTH) {
                return element;
            }
        }
        return null;
    }

    document.addEventListener("click", function (event) {
        if (running || !(event.target instanceof Element) || event.target.closest(IGNORE)) {
            return;
        }
        var box = whiteBox(event.target);
        if (!box) {
            return;
        }
        var now = Date.now();
        count = now - lastClick > MAX_PAUSE_MS || box !== lastBox ? 1 : count + 1;
        lastClick = now;
        lastBox = box;

        // Start loading the song early so it is ready on the last click.
        if (!audio) {
            audio = new Audio(soundUrl);
            audio.preload = "auto";
        }
        if (count >= CLICKS_NEEDED) {
            count = 0;
            running = true;
            swim(box, audio, function () {
                running = false;
            });
        }
    });

    // Stop mobile browsers from zooming in on fast taps on white boxes;
    // pinch zoom still works.
    document.addEventListener("touchstart", function (event) {
        var box = event.target instanceof Element && whiteBox(event.target);
        if (box) {
            box.style.touchAction = "manipulation";
        }
    }, { passive: true });

    function swim(box, audio, done) {
        var selection = window.getSelection && window.getSelection();
        if (selection) {
            selection.removeAllRanges();
        }

        // Play inside the click handler: mobile browsers only allow audio
        // that starts from a user gesture.
        audio.currentTime = 0;
        var playing = audio.play();
        if (playing && playing.catch) {
            playing.catch(function () {});
        }

        // A strip just above the box that clips the fin at the box edges, so
        // the fin only shows above the box and the rest of the shark seems to
        // be behind it. Below the sticky navbar (z-index 1020).
        var water = document.createElement("div");
        water.setAttribute("aria-hidden", "true");
        water.style.cssText = "position:fixed;overflow:hidden;pointer-events:none;z-index:1000;";
        var fin = document.createElement("img");
        fin.src = imageUrl;
        fin.alt = "";
        fin.className = "nodeco"; // no rounded corners or box shadow from the global img style
        fin.style.cssText =
            "position:absolute;left:0;bottom:0;display:block;width:" + FIN_WIDTH * 100 + "%;height:auto;";
        water.appendChild(fin);
        document.body.appendChild(water);

        // Keep the strip on the top edge of the box while scrolling or resizing.
        var frame;
        function follow() {
            var rect = box.getBoundingClientRect();
            var height = rect.width * FIN_WIDTH * FIN_RATIO;
            water.style.left = rect.left + "px";
            water.style.width = rect.width + "px";
            water.style.top = rect.top - height + "px";
            water.style.height = height + "px";
            frame = requestAnimationFrame(follow);
        }
        follow();

        var duration = isFinite(audio.duration) && audio.duration > 0
            ? audio.duration * 1000
            : FALLBACK_DURATION_MS;

        // The fin pops up at the left end of the box, swims to the right end
        // and sinks back down. The fin is a tenth of the box, so moving it 900%
        // of its own width puts it at the right end.
        var end = (1 / FIN_WIDTH - 1) * 100 + "%";
        var surface = Math.min(POP_MS / duration, 0.2);
        var animation = fin.animate(
            [
                { offset: 0, transform: "translate(0, 100%)", easing: "ease-out" },
                { offset: surface, transform: "translate(0, 0)", easing: "ease-in-out" },
                { offset: 1 - surface, transform: "translate(" + end + ", 0)", easing: "ease-in" },
                { offset: 1, transform: "translate(" + end + ", 100%)" },
            ],
            { duration: duration, fill: "forwards" }
        );
        animation.onfinish = function () {
            cancelAnimationFrame(frame);
            audio.pause();
            water.remove();
            done();
        };
    }
})();
