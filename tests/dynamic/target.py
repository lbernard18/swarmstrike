from flask import Flask, request

app = Flask(__name__)

@app.route('/test', methods=['POST'])
def test_endpoint():
    user_input = request.form.get('input')
    
    if user_input:
        eval(user_input) 
        
    return "App survived"

if __name__ == '__main__':
    app.run(port=5000)