import {readFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {inspect} from './inspect.mjs';
const request=JSON.parse(readFileSync(0,'utf8'));
const base=pathToFileURL(process.argv[2]+'/web/v12/').href;
console.log(JSON.stringify(await inspect(base,request)));
