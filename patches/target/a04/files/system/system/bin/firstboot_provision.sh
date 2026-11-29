#!/system/bin/sh
[ -f /data/local/tmp/keepwizard ] && exit 0
[ "$(getprop persist.debug.keepwizard)" = "1" ] && exit 0
# One UI 7 port (A04): the Samsung SetupWizard hangs on a black screen on this
# vendor/OS combination, so mark the device provisioned and skip the wizards.
if [ "$(settings get secure user_setup_complete)" != "1" ]; then
  settings put secure user_setup_complete 1
  settings put global device_provisioned 1
  pm disable-user --user 0 com.sec.android.app.SecSetupWizard >/dev/null 2>&1
  pm disable-user --user 0 com.google.android.setupwizard >/dev/null 2>&1
  am force-stop com.sec.android.app.SecSetupWizard >/dev/null 2>&1
  am force-stop com.google.android.setupwizard >/dev/null 2>&1
fi

# Personal Data Intelligence needs usage-access appop
appops set com.samsung.android.smartsuggestions android:get_usage_stats allow >/dev/null 2>&1
