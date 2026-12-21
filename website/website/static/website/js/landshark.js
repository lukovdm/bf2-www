// Easter egg: click the white page content 10 times quickly and a land shark
// swims across the screen while the Jaws theme plays.
(function () {
    var CLICKS_NEEDED = 10;
    var MAX_PAUSE_MS = 1500; // the count resets after a pause longer than this
    var FALLBACK_DURATION_MS = 10000; // used when the audio duration is unknown
    var IGNORE = "a, button, input, select, textarea, label, summary, [role=button]";

    var script = document.currentScript;
    var imageUrl = script.dataset.image;
    var soundUrl = script.dataset.sound;

    function init() {
        var content = document.querySelector(".page-content");
        if (!content) {
            return;
        }
        // Stop mobile browsers from zooming in on fast taps; pinch zoom still works.
        content.style.touchAction = "manipulation";

        var count = 0;
        var lastClick = 0;
        var running = false;
        var audio = null;

        content.addEventListener("click", function (event) {
            if (running || event.target.closest(IGNORE)) {
                return;
            }
            var now = Date.now();
            count = now - lastClick > MAX_PAUSE_MS ? 1 : count + 1;
            lastClick = now;

            // Start loading the song early so it is ready on the last click.
            if (!audio) {
                audio = new Audio(soundUrl);
                audio.preload = "auto";
            }
            if (count >= CLICKS_NEEDED) {
                count = 0;
                running = true;
                swim(audio, function () {
                    running = false;
                });
            }
        });
    }

    function swim(audio, done) {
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

        var ocean = document.createElement("div");
        ocean.setAttribute("aria-hidden", "true");
        ocean.style.cssText =
            "position:fixed;inset:0;overflow:hidden;pointer-events:none;z-index:2000;";
        var shark = document.createElement("img");
        shark.src = imageUrl;
        shark.alt = "";
        shark.className = "nodeco"; // no rounded corners or box shadow from the global img style
        shark.style.cssText =
            "position:absolute;left:0;bottom:0;display:block;width:clamp(120px,35vw,280px);height:auto;";
        ocean.appendChild(shark);
        document.body.appendChild(ocean);

        var duration = isFinite(audio.duration) && audio.duration > 0
            ? audio.duration * 1000
            : FALLBACK_DURATION_MS;

        var animation = shark.animate(
            [
                { transform: "translateX(-100%)" },
                { transform: "translateX(100vw)" },
            ],
            { duration: duration, easing: "ease-in-out", fill: "forwards" }
        );
        animation.onfinish = function () {
            audio.pause();
            ocean.remove();
            done();
        };
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
