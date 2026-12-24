/*
 * Show the help text of the "?" icons in the admin (e.g. in the headers of
 * inline tables) when hovering or focusing them.
 *
 * Django only puts the help text in the title attribute of the icon, which
 * some browsers never show as a tooltip. The icon is wrapped in a span with
 * the text, admin-theme.css shows it.
 */
(function () {
  "use strict";
  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("img.help-tooltip[title]").forEach(function (icon) {
      const wrapper = document.createElement("span");
      wrapper.className = "bf2-help-tooltip";
      wrapper.tabIndex = 0;
      wrapper.dataset.help = icon.title;
      wrapper.setAttribute("aria-label", icon.title);
      icon.removeAttribute("title");
      icon.parentNode.insertBefore(wrapper, icon);
      wrapper.appendChild(icon);
    });
  });
})();
