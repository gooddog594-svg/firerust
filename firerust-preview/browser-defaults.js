// Gecko Browser defaults.
pref("datareporting.healthreport.uploadEnabled", false);
pref("datareporting.policy.dataSubmissionEnabled", false);
pref("app.shield.optoutstudies.enabled", false);
pref("browser.newtabpage.activity-stream.showSponsored", false);
pref("browser.newtabpage.activity-stream.showSponsoredTopSites", false);
pref("browser.topsites.contile.enabled", false);
pref("browser.urlbar.suggest.quicksuggest.sponsored", false);

// Start with a blank page and avoid fetching optional dashboard content.
pref("browser.startup.homepage", "about:blank");
pref("browser.newtabpage.enabled", false);
pref("browser.startup.homepage.abouthome_cache.enabled", false);
pref("browser.places.speculativeConnect.enabled", false);
pref("browser.urlbar.quicksuggest.online.enabled", false);
pref("browser.newtabpage.activity-stream.feeds.topsites", false);
pref("browser.newtabpage.activity-stream.feeds.section.highlights", false);
pref("browser.newtabpage.activity-stream.showSearch", false);
pref("browser.newtabpage.activity-stream.discoverystream.enabled", false);
pref("browser.newtab.preload", false);
pref("browser.newtabpage.activity-stream.showWeather", false);
pref("browser.newtabpage.activity-stream.feeds.section.topstories", false);

// Wait for navigation before connecting to a predicted address-bar result.
pref("browser.urlbar.speculativeConnect.enabled", false);

// Avoid spare content processes and speculative page downloads.
pref("dom.ipc.processPrelaunch.enabled", false);
pref("network.prefetch-next", false);
pref("network.predictor.enabled", false);
pref("browser.search.suggest.enabled", false);
pref("browser.ml.enable", false);
pref("browser.ml.chat.enabled", false);

// Minimal browsing interface. Keep the extension manager and toolbar actions.
pref("toolkit.legacyUserProfileCustomizations.stylesheets", true);
pref("browser.tabs.hoverPreview.enabled", false);
pref("browser.tabs.groups.smart.enabled", false);
pref("browser.translations.enable", false);
pref("identity.fxaccounts.enabled", false);
pref("browser.discovery.enabled", false);
pref("browser.newtabpage.activity-stream.asrouter.userprefs.cfr.addons", false);
pref("browser.newtabpage.activity-stream.asrouter.userprefs.cfr.features", false);
pref("browser.urlbar.suggest.weather", false);
pref("browser.urlbar.suggest.trending", false);
pref("browser.urlbar.suggest.quicksuggest.nonsponsored", false);
pref("browser.urlbar.suggest.yelp", false);
pref("browser.urlbar.suggest.yelpRealtime", false);

// Keep first launch focused on the browser.
pref("browser.shell.checkDefaultBrowser", false);
pref("startup.homepage_welcome_url", "");
pref("startup.homepage_welcome_url.additional", "");

// Defer restored background tabs, including pinned tabs, until selected.
pref("browser.sessionstore.restore_on_demand", true);
pref("browser.sessionstore.restore_pinned_tabs_on_demand", true);

// Use Gecko tracking protection and memory pressure handling.
pref("browser.contentblocking.category", "strict");
pref("privacy.trackingprotection.enabled", true);
pref("browser.tabs.unloadOnLowMemory", true);
pref("browser.tabs.unloadTabInContextMenu", true);
// Under memory pressure, let Gecko consider tabs inactive for one minute.
pref("browser.tabs.min_inactive_duration_before_unload", 60000);

// No dashboard thumbnails or optional address-bar providers in the minimal UI.
// Keep history, bookmarks, open tabs and direct Google searches available.
// Do not initialise the unused Firefox Suggest Rust store or optional providers.
// Keep local history, bookmarks, open tabs, and direct Google search intact.
pref("browser.urlbar.quicksuggest.rustEnabled", false);
pref("browser.urlbar.suggest.clipboard", false);
pref("browser.urlbar.suggest.flightStatus", false);
pref("browser.urlbar.suggest.market", false);
pref("browser.urlbar.suggest.wikipedia", false);
pref("browser.urlbar.suggest.amp", false);
pref("browser.urlbar.suggest.realtimeOptIn", false);
pref("browser.urlbar.suggest.importantDates", false);
pref("browser.urlbar.suggest.sports", false);
pref("browser.pagethumbnails.capturing_disabled", true);
pref("browser.urlbar.suggest.topsites", false);
pref("browser.urlbar.suggest.remotetab", false);
pref("browser.urlbar.suggest.addons", false);
pref("browser.urlbar.suggest.mdn", false);
pref("browser.urlbar.suggest.temporal", false);
pref("browser.urlbar.suggest.quickactions", false);
pref("browser.urlbar.suggest.recentsearches", false);

// Avoid periodic Windows taskbar recent/frequent site list refreshes.
pref("browser.taskbar.lists.enabled", false);

// Avoid optional product tours, feedback prompts and Smart Window model preloading.
pref("browser.uitour.enabled", false);
pref("messaging-system.askForFeedback", false);
pref("browser.smartwindow.autoTabGrouping.preloadModels", false);
