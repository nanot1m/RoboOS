import Foundation
import Vision
let names: [VNHumanHandPoseObservation.JointName] = [
 .wrist,.thumbIP,.thumbTip,.indexMCP,.indexPIP,.indexTip,
 .middleMCP,.middlePIP,.middleTip,.ringMCP,.ringPIP,.ringTip,
 .littleMCP,.littlePIP,.littleTip]
func landmarks(_ hand: VNHumanHandPoseObservation) -> [[Int]] {
 names.map { name in
  guard let p = try? hand.recognizedPoint(name),p.confidence > 0.25 else{return []}
  return [Int(p.location.x*320),Int((1-p.location.y)*240)]
 }
}
while let line=readLine(){
 autoreleasepool {
  do {
   let scan=line.hasPrefix("?")
   guard let data=Data(base64Encoded:scan ? String(line.dropFirst()) : line) else {throw CocoaError(.fileReadCorruptFile)}
   let faces=VNDetectFaceRectanglesRequest()
   let hands=VNDetectHumanHandPoseRequest()
   hands.maximumHandCount=2
   let handler=VNImageRequestHandler(data:data,options:[:])
   try handler.perform([faces])
   try? handler.perform([hands])
   let boxes=(faces.results ?? []).filter{$0.confidence > 0.6 && $0.boundingBox.width>0.075}.map{$0.boundingBox}.sorted{$0.width>$1.width}
   let rects=boxes.map{b in [Int((b.midX-0.5)*200),Int((0.5-b.midY)*200),Int(b.width*320),Int(b.height*240)]}
   var result:[String:Any]=["faces":rects,"hands":(hands.results ?? []).map(landmarks)]
   if scan && boxes.isEmpty {
    let pets=VNRecognizeAnimalsRequest()
    do {
     try handler.perform([pets])
     for pet in pets.results ?? [] {
      guard let label=pet.labels.first, label.identifier=="Cat" else {continue}
      let box=pet.boundingBox
      if box.width<0.08 || box.height<0.08 {continue}
      result["cat"]=[Int((box.midX-0.5)*200),Int((0.5-box.midY)*200),Int(label.confidence*100)]
      break
     }
    } catch { result["animalError"]=true }
   }
   let json=try JSONSerialization.data(withJSONObject:result)
   print(String(decoding:json,as:UTF8.self))
  } catch {print("error")}
  fflush(stdout)
 }
}
