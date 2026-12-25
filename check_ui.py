from unittest.mock import patch
mock_feed=patch('karachi_tracker.query',return_value=None)
mock_feed.start()
from streamlit.testing.v1 import AppTest
app=AppTest.from_file('app.py',default_timeout=30).run()
assert not app.exception,[x.message for x in app.exception]
print([x.label for x in app.tabs])
def widget(group,prefix):
    return next(x for x in getattr(app,group) if x.label.startswith(prefix))
def run():
    app.run()
    assert not app.exception,[x.message for x in app.exception]
assert not app.tabs and len(app.selectbox)==2
app.selectbox[0].select("NIPA")
app.selectbox[1].select("Johar")
run()
app.button[0].click()
run()
assert any("R-2" in x.value for x in app.subheader)
assert any("live time" in x.value for x in app.caption)
widget("button","Mazeed").click()
run()
assert len(app.tabs)==6
widget('number_input','Kharch').set_value(60)
widget('number_input','Bacha').set_value(20)
widget('number_input','Apna maloom').set_value(70)
run()
assert any('Rs 0 ' in x.value for x in app.success)
widget('number_input','Apna maloom').set_value(80)
run()
assert any('Rs 10 ' in x.value for x in app.error)
widget('multiselect','Jo service').select('R-2')
run()
assert len([x for x in app.number_input if x.label.startswith('Apna maloom')])==2
widget('checkbox','Sirf reviewed').check()
run()
assert any('match nahi' in x.value for x in app.info)
print('Integrated UI passed')
mock_feed.stop()
